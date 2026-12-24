/*
 * Sandbox-only helper for unprivileged builds in user namespaces that map
 * only one ID. chown() to unmapped IDs (for example root:shadow on
 * /usr/sbin/unix_chkpwd) returns EINVAL; dpkg treats that as fatal.
 * This preload makes those specific failures non-fatal. It is never installed
 * into the image and is removed by scripts/configure-rootfs.sh.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <unistd.h>
#include <sys/types.h>

static int ok(int r, int e) {
    if (r == -1 && (e == EINVAL || e == EPERM || e == ENOSYS)) {
        errno = 0;
        return 0;
    }
    errno = e;
    return r;
}

int chown(const char *p, uid_t u, gid_t g) {
    static int (*real)(const char *, uid_t, gid_t);
    if (!real) real = dlsym(RTLD_NEXT, "chown");
    if (!real) { errno = ENOSYS; return 0; }
    int e; int r = real(p, u, g); e = errno; return ok(r, e);
}

int lchown(const char *p, uid_t u, gid_t g) {
    static int (*real)(const char *, uid_t, gid_t);
    if (!real) real = dlsym(RTLD_NEXT, "lchown");
    if (!real) { errno = ENOSYS; return 0; }
    int e; int r = real(p, u, g); e = errno; return ok(r, e);
}

int fchown(int fd, uid_t u, gid_t g) {
    static int (*real)(int, uid_t, gid_t);
    if (!real) real = dlsym(RTLD_NEXT, "fchown");
    if (!real) { errno = ENOSYS; return 0; }
    int e; int r = real(fd, u, g); e = errno; return ok(r, e);
}

int fchownat(int d, const char *p, uid_t u, gid_t g, int f) {
    static int (*real)(int, const char *, uid_t, gid_t, int);
    if (!real) real = dlsym(RTLD_NEXT, "fchownat");
    if (!real) { errno = ENOSYS; return 0; }
    int e; int r = real(d, p, u, g, f); e = errno; return ok(r, e);
}
