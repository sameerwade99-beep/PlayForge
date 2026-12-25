#ifndef PF379_VK_OCCLUSION_H
#define PF379_VK_OCCLUSION_H
typedef void (*pf379_emit_fn)(const char *, ...);
/* 1 actual synthetic pass, 0 stopped/error, -1 pending GPU work unknown:
 * flush report, stop other GPU probes, end isolated process. */
int pf379_vk_occlusion(pf379_emit_fn emit);
#endif
