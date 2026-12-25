#ifndef PF380_VK_OCCLUSION_H
#define PF380_VK_OCCLUSION_H
typedef void (*pf380_emit_fn)(const char *, ...);
/* 1 exact query-copy and CPU/pixel PASS; 0 stopped/mismatch; -1 pending
 * GPU work not confirmed complete: stop further GPU work and finish
 * isolated process after flushing report. */
int pf380_vk_occlusion(pf380_emit_fn emit);
#endif
