#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* Fixed non-code data, diagnostic only. Never execute mapped bytes.
 * No fallback mapping or policy changes after a refusal. */
static int check_mapping(int fd, size_t size, int dirty)
{
    const char *name = dirty ? "PRIVATE_COW_RW_TO_RX" : "PRIVATE_R_TO_RX";
    void *p = mmap(NULL, size, dirty ? PROT_READ | PROT_WRITE : PROT_READ,
                   MAP_PRIVATE, fd, 0);
    if (p == MAP_FAILED) {
        int err = errno;
        printf("%s mmap errno=%d (%s)\n", name, err, strerror(err));
        return 1;
    }
    if (dirty) {
        volatile unsigned char *data = p;
        data[0] ^= 1u;
    }
    errno = 0;
    int rc = mprotect(p, size, PROT_READ | PROT_EXEC);
    int err = errno;
    printf("%s mprotect rc=%d errno=%d (%s); bytes never executed\n",
           name, rc, err, err ? strerror(err) : "none");
    if (munmap(p, size)) return 1;
    return rc != 0;
}

int main(int argc, char **argv)
{
    (void)argv;
    if (argc != 1) return 20;
    long page = sysconf(_SC_PAGESIZE);
    if (page < 4096 || page > 65536) return 21;
    int fd = open("memory-data.bin", O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return 22;
    struct stat st;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != 65536) {
        close(fd);
        return 23;
    }
    printf("Native page size: %ld\n", page);
    int clean = check_mapping(fd, (size_t)page, 0);
    int dirty = check_mapping(fd, (size_t)page, 1);
    if (close(fd)) return 24;
    puts(clean || dirty ? "PLAYFORGE_NATIVE_MPROTECT_REFUSED_OR_FAILED"
                        : "PLAYFORGE_NATIVE_MPROTECT_BOTH_PERMITTED");
    puts("PLAYFORGE_NATIVE_MEMORY_AUDIT_COMPLETE");
    return 0;
}
