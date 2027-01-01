/* Private libEGL.so for Gecko only. Depend on Sailfish libEGL.so.1 for the
 * standard functions. Keep presentation on the Wayland path in libhybris. */
#include <dlfcn.h>
#include <string.h>
#include <stdio.h>
#include <stdatomic.h>

typedef void (*Proc)(void);
extern unsigned eglSwapBuffers(void *, void *);

static unsigned present(void *display, void *surface, const int *rects, int count)
{
    static atomic_flag reported = ATOMIC_FLAG_INIT;
    unsigned result = eglSwapBuffers(display, surface);
    if (result && !atomic_flag_test_and_set(&reported))
        fputs("SailFox: first full EGL swap succeeded\n", stderr);
    return result;
}

Proc eglGetProcAddress(const char *name)
{
    if (!strcmp(name, "eglSwapBuffersWithDamageEXT") ||
        !strcmp(name, "eglSwapBuffersWithDamageKHR"))
        return (Proc)present;
    Proc (*next)(const char *) = dlsym(RTLD_NEXT, "eglGetProcAddress");
    return next ? next(name) : NULL;
}
