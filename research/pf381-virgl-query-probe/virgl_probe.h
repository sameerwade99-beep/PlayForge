#ifndef PF381_VIRGL_PROBE_H
#define PF381_VIRGL_PROBE_H
typedef void (*pf381_virgl_emit_fn)(const char *,...);
int pf381_virgl_probe(const char *native_dir,pf381_virgl_emit_fn emit);
#endif
