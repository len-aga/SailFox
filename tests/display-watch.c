/* Run in an isolated process. Exit 0 for SIGTERM, 1 for the fallback,
   2 for timeouts or unexpected reads. */
#include "../native/display-watch.h"
#include <sys/socket.h>
static void finished(int sig) { _exit(0); }
int main(int argc, char **argv)
{
    int pair[2];
    char byte;
    if (socketpair(AF_UNIX, SOCK_STREAM, 0, pair))
        return 2;
    signal(SIGTERM, argc > 1 ? SIG_IGN : finished);
    monitor_display(pair[0]);
    if (write(pair[1], "x", 1) != 1)
        return 2;
    g_usleep(200000);
    if (recv(pair[0], &byte, 1, MSG_DONTWAIT) != 1 || byte != 'x')
        return 2;
    close(pair[1]);
    g_usleep(18000000);
    return 2;
}
