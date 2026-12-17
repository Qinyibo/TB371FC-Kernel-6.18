/* SPDX-License-Identifier: MIT */
#define _POSIX_C_SOURCE 200809L

#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <fcntl.h>
#include <gbm.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int check_pixels(void)
{
    static const GLubyte red[] = {255, 0, 0, 255};
    static const GLubyte green[] = {0, 255, 0, 255};
    GLubyte left[4] = {0};
    GLubyte right[4] = {0};
    GLuint framebuffer = 0;
    GLuint storage = 0;
    int result = 1;

    glGenFramebuffers(1, &framebuffer);
    glGenRenderbuffers(1, &storage);
    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glBindRenderbuffer(GL_RENDERBUFFER, storage);
    glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA4, 16, 8);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, storage);
    if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) {
        fputs("The GLES test framebuffer is incomplete.\n", stderr);
        goto done;
    }

    glDisable(GL_DITHER);
    glClearColor(1, 0, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    glEnable(GL_SCISSOR_TEST);
    glScissor(8, 0, 8, 8);
    glClearColor(0, 1, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    glDisable(GL_SCISSOR_TEST);
    glReadPixels(2, 4, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, left);
    glReadPixels(12, 4, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, right);
    if (glGetError() != GL_NO_ERROR || memcmp(left, red, sizeof(red)) ||
        memcmp(right, green, sizeof(green))) {
        fputs("GLES red/green pixel readback did not match.\n", stderr);
        goto done;
    }

    puts("PASS Adreno 650 GLES red/green pixel readback");
    result = 0;
done:
    glDeleteRenderbuffers(1, &storage);
    glDeleteFramebuffers(1, &framebuffer);
    return result;
}

int main(int argc, char **argv)
{
    static const EGLint config_attrs[] = {
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE
    };
    static const EGLint context_attrs[] = {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE};
    EGLDisplay display = EGL_NO_DISPLAY;
    EGLContext context = EGL_NO_CONTEXT;
    struct gbm_device *gbm;
    const char *renderer;
    EGLConfig config;
    EGLint count;
    int result = 1;
    int fd;

    if (argc != 2) {
        fprintf(stderr, "Usage: %s /dev/dri/renderD128\n", argv[0]);
        return 2;
    }
    fd = open(argv[1], O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        perror(argv[1]);
        return 1;
    }
    gbm = gbm_create_device(fd);
    if (!gbm) {
        fputs("GBM could not initialize the specified render node.\n", stderr);
        close(fd);
        return 1;
    }

    display = eglGetPlatformDisplay(EGL_PLATFORM_GBM_KHR, gbm, NULL);
    if (display == EGL_NO_DISPLAY || !eglInitialize(display, NULL, NULL) ||
        !eglBindAPI(EGL_OPENGL_ES_API) ||
        !eglChooseConfig(display, config_attrs, &config, 1, &count) || count != 1) {
        fprintf(stderr, "EGL GBM initialization failed: 0x%x\n", eglGetError());
        goto done;
    }
    context = eglCreateContext(display, config, EGL_NO_CONTEXT, context_attrs);
    if (context == EGL_NO_CONTEXT ||
        !eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, context)) {
        fprintf(stderr, "Could not make the surfaceless GLES context current: 0x%x\n", eglGetError());
        goto done;
    }
    renderer = (const char *)glGetString(GL_RENDERER);
    printf("GL_RENDERER=%s\n", renderer ? renderer : "(unavailable)");
    if (!renderer || (!strstr(renderer, "FD650") &&
                      !(strstr(renderer, "Adreno") && strstr(renderer, "650")))) {
        fputs("An Adreno 650 renderer is required.\n", stderr);
        goto done;
    }
    result = check_pixels();

done:
    if (display != EGL_NO_DISPLAY) {
        if (context != EGL_NO_CONTEXT) {
            eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
            eglDestroyContext(display, context);
        }
        eglTerminate(display);
    }
    gbm_device_destroy(gbm);
    close(fd);
    return result;
}
