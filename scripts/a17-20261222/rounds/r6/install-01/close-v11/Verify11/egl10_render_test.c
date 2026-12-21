#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    EGLDisplay dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (dpy == EGL_NO_DISPLAY || !eglInitialize(dpy, NULL, NULL)) { printf("INIT_FAIL\n"); return 1; }
    const EGLint attr[] = {
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
        EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
        EGL_RED_SIZE, 10, EGL_GREEN_SIZE, 10, EGL_BLUE_SIZE, 10, EGL_ALPHA_SIZE, 2,
        EGL_NONE
    };
    EGLConfig cfg = NULL; EGLint nc = 0;
    if (!eglChooseConfig(dpy, attr, &cfg, 1, &nc) || nc < 1) { printf("NO_CFG10\n"); return 2; }
    EGLint vis = 0; eglGetConfigAttrib(dpy, cfg, EGL_NATIVE_VISUAL_ID, &vis);
    const EGLint pb[] = { EGL_WIDTH, 16, EGL_HEIGHT, 16, EGL_NONE };
    EGLSurface surf = eglCreatePbufferSurface(dpy, cfg, pb);
    if (surf == EGL_NO_SURFACE) { printf("PBUF_FAIL 0x%x\n", eglGetError()); return 3; }
    const EGLint ctxa[] = { EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE };
    EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctxa);
    if (ctx == EGL_NO_CONTEXT) { printf("CTX_FAIL 0x%x\n", eglGetError()); return 4; }
    if (!eglMakeCurrent(dpy, surf, surf, ctx)) { printf("MAKECUR_FAIL 0x%x\n", eglGetError()); return 5; }
    /* Pick values that round differently in 8-bit vs 10-bit (e.g. 500/1023=0.48876 vs 125/255=0.49020) */
    glClearColor(500.0f/1023.0f, 701.0f/1023.0f, 202.0f/1023.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    glFinish();
    uint32_t px = 0;
    glReadPixels(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_INT_2_10_10_10_REV, &px);
    GLenum err = glGetError();
    uint32_t r = px & 0x3ff, g = (px >> 10) & 0x3ff, b = (px >> 20) & 0x3ff, a = (px >> 30) & 0x3;
    printf("EGL10_RENDER vis=%d glErr=0x%x px=0x%08x RGBA10=(%u,%u,%u,%u) expect=(500,701,202,3) renderer=%s\n",
           vis, err, px, r, g, b, a, glGetString(GL_RENDERER));
    eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(dpy, ctx);
    eglDestroySurface(dpy, surf);
    eglTerminate(dpy);
    return (err == GL_NO_ERROR && r >= 499 && r <= 501 && g >= 700 && g <= 702 && b >= 201 && b <= 203 && a == 3) ? 0 : 6;
}
