/* Monitor the browser's own compositor socket without reading GTK events. */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <unistd.h>
#include <glib.h>

static gpointer watch_display(gpointer data)
{
    struct pollfd socket = { .fd = GPOINTER_TO_INT(data), .events = 0 };
    int result;
    do {
        result = poll(&socket, 1, -1);
    } while (result < 0 && errno == EINTR);
    close(socket.fd);
    if (result <= 0 || !(socket.revents & (POLLHUP | POLLERR)))
        return NULL;

    /* Gecko normally schedules its own shutdown. The GTK thread may be
       blocked, so neither the deadline nor the fallback uses its event loop. */
    g_message("SailFox: Wayland connection lost, waiting for Firefox to exit");
    g_usleep(5 * G_USEC_PER_SEC);
    kill(getpid(), SIGTERM);
    g_usleep(10 * G_USEC_PER_SEC);
    _exit(1);
}

static void monitor_display(int fd)
{
    int copy = fcntl(fd, F_DUPFD_CLOEXEC, 3);
    if (copy < 0)
        return;
    GThread *thread = g_thread_try_new("display-watch", watch_display,
                                       GINT_TO_POINTER(copy), NULL);
    if (thread)
        g_thread_unref(thread);
    else
        close(copy);
}
