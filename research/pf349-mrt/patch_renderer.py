#!/usr/bin/env python3
"""PF349 ordinary GLES output locations must be explicitly bound when dual-source is exposed.
Apply to exact PF348 trace-instrumented PF256B renderer. Dual source and desktop semantics unchanged."""
import pathlib,re,sys
p=pathlib.Path(sys.argv[1])
s=p.read_text()
assert 'PF252A_DUAL_SRC_BLEND_DISABLED' not in s
assert s.count('static void pf348_trace_link(GLuint program)')==1
def one(a,b,n=1):
    global s
    assert s.count(a)==n,(a,s.count(a),n)
    s=s.replace(a,b)
anchor='static void pf348_trace_link(GLuint program)'
helper=r'''
/* Ordinary MRT outputs all have index zero; dual-source alone uses index one.
 * Preserve explicit locations in the shader and unchanged desktop binding.
 * The GLES translator omits ordinary layout qualifiers when dual-source is
 * available, so bind its recorded color semantic locations on that path too. */
static void pf349_trace_bind(GLuint program, int loc, int index, const char *name, const char *mode)
{
   static unsigned count;
   const char *opt=getenv("PLAYFORGE_PF348_TRACE");
   if (opt && !strcmp(opt,"1") && __atomic_fetch_add(&count,1,__ATOMIC_RELAXED)<64)
      fprintf(stderr,"PF349_BIND program=%u mode=%s loc=%d index=%d name=%s\n",program,mode,loc,index,name);
}
static void pf349_bind_ordinary(GLuint program, int loc, const char *name)
{
   /* Caller preserves the existing feature gate. */
   pf349_trace_bind(program,loc,0,name,"ordinary");
   if (vrend_state.use_gles)
      glBindFragDataLocationIndexedEXT(program,loc,0,name);
   else
      glBindFragDataLocationIndexed(program,loc,0,name);
}
'''
# vrend_state declaration must precede helper.
assert s.index('vrend_state')<s.index(anchor)
one(anchor,helper+anchor)
# Single nonzero semantic also needs binding when GLES translator omits layout.
# Only extend GLES, preserve desktop invocation and dual-source range.
one('if (type == PIPE_SHADER_FRAGMENT && shader->sel->sinfo.num_outputs > 1) {',
    'if (type == PIPE_SHADER_FRAGMENT && (shader->sel->sinfo.num_outputs > 1 ||\n       (vrend_state.use_gles && shader->sel->sinfo.num_outputs == 1))) {')
one('bool dual_src_linked = util_blend_state_is_dual(&sub_ctx->blend_state, 0);',
    'bool dual_src_linked = shader->sel->sinfo.num_outputs > 1 && util_blend_state_is_dual(&sub_ctx->blend_state, 0);')
one('if (fs->sel->sinfo.num_outputs > 1) {',
    'if (fs->sel->sinfo.num_outputs > 1 || (vrend_state.use_gles && fs->sel->sinfo.num_outputs == 1)) {')
one('sprog->dual_src_linked = util_blend_state_is_dual(&sub_ctx->blend_state, 0);',
    'sprog->dual_src_linked = fs->sel->sinfo.num_outputs > 1 && util_blend_state_is_dual(&sub_ctx->blend_state, 0);')
# Both separable and combined linker pathways have the same omitted GLES branch.
one('} else if (!vrend_state.use_gles && has_feature(feat_dual_src_blend)) {','} else if (has_feature(feat_dual_src_blend)) {',2)
comment='''/* On GLES without dual source blending we emit the layout directly in the shader
          * so there is no need to define the binding here */'''
one(comment,'''/* Without dual-source support, GLES emits locations directly in GLSL.
          * With dual-source support, the ordinary output semantics need index-zero bindings. */''',2)
pat=r'glBindFragDataLocationIndexed\(shader->program_id,\s*shader->sel->sinfo.fs_output_layout\[i\],\s*0, buf\);'
s,n=re.subn(pat,'pf349_bind_ordinary(shader->program_id,\n                                   shader->sel->sinfo.fs_output_layout[i], buf);',s)
assert n==1,n
one('glBindFragDataLocationIndexed(fs_id, fs->sel->sinfo.fs_output_layout[i], 0, buf);','pf349_bind_ordinary(fs_id, fs->sel->sinfo.fs_output_layout[i], buf);')
# Dual src calls remain exactly the same; log only, do not change binding.
for prog in ("shader->program_id","fs_id"):
    a=f'glBindFragDataLocationIndexedEXT({prog}, 0, 0, "fsout_c0");'
    one(a,f'pf349_trace_bind({prog},0,0,"fsout_c0","dual");\n                pf349_trace_bind({prog},0,1,"fsout_c1","dual");\n                '+a)
# Read actual linked index, in addition to existing PF348 locations.
a='''glGetFragDataLocation(program, "fsout_c1"));'''
one(a,a+r'''
         if (!desktop && epoxy_has_gl_extension("GL_EXT_blend_func_extended"))
            fprintf(stderr,"PF349_LINK_INDEX program=%u c0=%d c1=%d\n",program,
                    glGetFragDataIndexEXT(program,"fsout_c0"),glGetFragDataIndexEXT(program,"fsout_c1"));
         else if (desktop && (ver>=33 || epoxy_has_gl_extension("GL_ARB_blend_func_extended")))
            fprintf(stderr,"PF349_LINK_INDEX program=%u c0=%d c1=%d\n",program,
                    glGetFragDataIndex(program,"fsout_c0"),glGetFragDataIndex(program,"fsout_c1"));''')
# Verify actual requested and active routing immediately at the original MRT setup.
a='glDrawBuffers(sub_ctx->nr_cbufs, buffers);'
one(a,a+r'''
    {
       static unsigned count;
       const char *opt=getenv("PLAYFORGE_PF348_TRACE");
       if (sub_ctx->nr_cbufs>=2 && opt && !strcmp(opt,"1") &&
           __atomic_fetch_add(&count,1,__ATOMIC_RELAXED)<24 &&
           epoxy_gl_version()>=30) {
          GLint d0=-1,d1=-1;
          glGetIntegerv(GL_DRAW_BUFFER0,&d0);
          glGetIntegerv(GL_DRAW_BUFFER1,&d1);
          fprintf(stderr,"PF349_DRAW_BUFFERS count=%u req0=0x%x req1=0x%x active0=0x%x active1=0x%x\n",
                  (unsigned)sub_ctx->nr_cbufs,(unsigned)buffers[0],(unsigned)buffers[1],d0,d1);
       }
    }''')
assert s.count('pf349_bind_ordinary(')==3
assert s.count('glBindFragDataLocationIndexedEXT(shader->program_id, 0, 1, "fsout_c1");')==1
assert s.count('glBindFragDataLocationIndexedEXT(fs_id, 0, 1, "fsout_c1");')==1
p.write_text(s)
print("PF349_ORDINARY_GLES_INDEX0_BINDING_PATCH_TWO_SITES")
