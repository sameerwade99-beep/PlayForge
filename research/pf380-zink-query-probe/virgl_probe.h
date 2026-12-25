#ifndef PF380_VIRGL_PROBE_H
#define PF380_VIRGL_PROBE_H
typedef void (*pf380_virgl_emit_fn)(const char *format,...);
int pf380_virgl_probe(const char *native_dir,int fresh,pf380_virgl_emit_fn emit);
#endif
