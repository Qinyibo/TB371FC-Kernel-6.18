/* SPDX-License-Identifier: MIT */
#define _POSIX_C_SOURCE 200809L

#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <fcntl.h>
#include <gbm.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include <xf86drm.h>

static GLuint compile_shader(GLenum type, const char *source)
{
    GLint compiled = GL_FALSE;
    GLuint shader = glCreateShader(type);

    if (!shader)
        return 0;
    glShaderSource(shader, 1, &source, NULL);
    glCompileShader(shader);
    glGetShaderiv(shader, GL_COMPILE_STATUS, &compiled);
    if (!compiled) {
        char message[512] = "";
        glGetShaderInfoLog(shader, sizeof(message), NULL, message);
        fprintf(stderr, "GLES shader compilation failed: %s\n", message);
        glDeleteShader(shader);
        return 0;
    }
    return shader;
}

static void print_pixel(const char *side, const GLubyte *expected, const GLubyte *actual)
{
    printf("%s expected=%u,%u,%u,%u actual=%u,%u,%u,%u\n", side,
           expected[0], expected[1], expected[2], expected[3],
           actual[0], actual[1], actual[2], actual[3]);
}

static int check_pixels(void)
{
    static const GLubyte red[] = {255, 0, 0, 255};
    static const GLubyte green[] = {0, 255, 0, 255};
    static const GLfloat vertices[] = {-1, -1, 3, -1, -1, 3};
    GLubyte left[4] = {0};
    GLubyte right[4] = {0};
    GLuint framebuffer = 0;
    GLuint storage = 0;
    GLuint vertex_shader = 0;
    GLuint fragment_shader = 0;
    GLuint program = 0;
    GLint linked = GL_FALSE;
    GLint color;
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

    vertex_shader = compile_shader(GL_VERTEX_SHADER,
                                  "attribute vec2 position; void main() { gl_Position = vec4(position, 0.0, 1.0); }");
    fragment_shader = compile_shader(GL_FRAGMENT_SHADER,
                                    "precision mediump float; uniform vec4 color; void main() { gl_FragColor = color; }");
    if (!vertex_shader || !fragment_shader)
        goto done;
    program = glCreateProgram();
    glAttachShader(program, vertex_shader);
    glAttachShader(program, fragment_shader);
    glBindAttribLocation(program, 0, "position");
    glLinkProgram(program);
    glGetProgramiv(program, GL_LINK_STATUS, &linked);
    if (!linked) {
        fputs("The GLES test program did not link.\n", stderr);
        goto done;
    }
    glUseProgram(program);
    color = glGetUniformLocation(program, "color");
    glViewport(0, 0, 16, 8);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, vertices);
    glDisable(GL_DITHER);
    glUniform4f(color, 1, 0, 0, 1);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glEnable(GL_SCISSOR_TEST);
    glScissor(8, 0, 8, 8);
    glUniform4f(color, 0, 1, 0, 1);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glDisable(GL_SCISSOR_TEST);
    glReadPixels(2, 4, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, left);
    glReadPixels(12, 4, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, right);
    print_pixel("left", red, left);
    print_pixel("right", green, right);
    if (glGetError() != GL_NO_ERROR || memcmp(left, red, sizeof(red)) ||
        memcmp(right, green, sizeof(green))) {
        fputs("GLES red/green pixel readback did not match.\n", stderr);
        goto done;
    }

    puts("PASS Adreno 650 GLES red/green pixel readback");
    result = 0;
done:
    glDeleteProgram(program);
    glDeleteShader(vertex_shader);
    glDeleteShader(fragment_shader);
    glDeleteRenderbuffers(1, &storage);
    glDeleteFramebuffers(1, &framebuffer);
    return result;
}

int main(int argc, char **argv)
{
    static const EGLint config_attrs[] = {
        EGL_SURFACE_TYPE, EGL_DONT_CARE, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE
    };
    static const EGLint context_attrs[] = {EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE};
    EGLDisplay display = EGL_NO_DISPLAY;
    EGLContext context = EGL_NO_CONTEXT;
    struct gbm_device *gbm;
    struct stat node_stat;
    drmVersionPtr version;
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
    if (fstat(fd, &node_stat) || !S_ISCHR(node_stat.st_mode) ||
        drmGetNodeTypeFromFd(fd) != DRM_NODE_RENDER) {
        fputs("The specified descriptor is not a DRM render node.\n", stderr);
        close(fd);
        return 1;
    }
    version = drmGetVersion(fd);
    if (!version || !version->name || strcmp(version->name, "msm")) {
        fputs("The render node must use the kernel MSM DRM driver.\n", stderr);
        if (version)
            drmFreeVersion(version);
        close(fd);
        return 1;
    }
    printf("DRM driver=%s node=%s major=%u minor=%u\n", version->name, argv[1],
           major(node_stat.st_rdev), minor(node_stat.st_rdev));
    drmFreeVersion(version);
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
