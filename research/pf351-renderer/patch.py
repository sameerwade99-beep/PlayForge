#!/usr/bin/env python3
"""PF351: apply proven plain ordinary GLES output declarations, keeping distinct dual variants.
Exact PF256B source plus PF348 diagnostic trace; no PF349 indexed ordinary bind change."""
import pathlib,sys,re
root=pathlib.Path(sys.argv[1])
def replace(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a),n)
    return s.replace(a,b)
h=root/'vrend_shader.h';s=h.read_text()
s=replace(s,'   int8_t fs_output_layout[12];','   int8_t fs_output_layout[12];\n   bool pf351_write_all_cbufs;')
s=replace(s,'         uint32_t available_color_in_bits : 4;','         uint32_t available_color_in_bits : 4;\n         uint32_t pf351_dual_src : 1;')
h.write_text(s)
p=root/'vrend_shader.c';s=p.read_text()
a='   if (ctx->cfg->use_gles) {\n      emit_ver_extf(glsl_strbufs, "#version %d es\\n", ctx->cfg->glsl_version);'
assert s.count(a)==1
i=s.rfind('\nstatic ',0,s.index(a));assert i>0
helper=r'''
/* A color broadcast shader is ordinary. Only two real color semantics and
 * an active dual-source blend state request the dual-source GLSL variant. */
static bool pf351_gles_dual_source(const struct dump_ctx *ctx)
{
   if (!ctx->cfg->has_dual_src_blend || !ctx->key->fs.pf351_dual_src ||
       ctx->write_all_cbufs)
      return false;
   bool c0 = false, c1 = false;
   for (unsigned i = 0; i < ctx->num_outputs; ++i) {
      if (ctx->outputs[i].name == TGSI_SEMANTIC_COLOR) {
         c0 |= ctx->outputs[i].sid == 0;
         c1 |= ctx->outputs[i].sid == 1;
      }
   }
   return c0 && c1;
}
'''
# Verify the actual type name from the pinned tree before writing.
assert 'struct dump_ctx {' in s
s=s[:i]+helper+s[i:]
s=replace(s,'         if (ctx->cfg->has_dual_src_blend)\n            emit_ext(glsl_strbufs, "EXT_blend_func_extended", "require");','         if (pf351_gles_dual_source(ctx))\n            emit_ext(glsl_strbufs, "EXT_blend_func_extended", "require");')
s=replace(s,'                !ctx->cfg->has_dual_src_blend)','                !pf351_gles_dual_source(ctx))')
s=replace(s,'   for(unsigned i = 0; i < ctx->num_outputs; i++) {\n      if (ctx->prog_type == TGSI_PROCESSOR_FRAGMENT) {','   sinfo->pf351_write_all_cbufs = ctx->write_all_cbufs;\n   for(unsigned i = 0; i < ctx->num_outputs; i++) {\n      if (ctx->prog_type == TGSI_PROCESSOR_FRAGMENT) {')
p.write_text(s)
p=root/'vrend_renderer.c';s=p.read_text()
assert 'PF252A_DUAL_SRC_BLEND_DISABLED' not in s and 'pf349_bind_ordinary' not in s
a='static bool vrend_link_separable_shader('
helper=r'''
/* Preserve original desktop decisions. GLES ordinary output locations are
 * declared directly, not bound through EXT. Use the shader's own variant key
 * and invariant token output information so a cached variant cannot be
 * mistaken for a dual-source variant after a blend-state change. */
static bool pf351_gles_dual_shader(const struct vrend_shader *shader)
{
   const struct vrend_shader_info *info = &shader->sel->sinfo;
   if (!shader->key.fs.pf351_dual_src || info->pf351_write_all_cbufs)
      return false;
   bool c0 = false, c1 = false;
   for (unsigned i = 0; i < (unsigned)info->num_outputs &&
        i < sizeof(info->fs_output_layout)/sizeof(info->fs_output_layout[0]); ++i) {
      c0 |= info->fs_output_layout[i] == 0;
      c1 |= info->fs_output_layout[i] == 1;
   }
   return c0 && c1;
}
static void pf351_trace_variant(const struct vrend_shader *shader, const char *path, bool dual)
{
   static unsigned count;
   const char *opt = getenv("PLAYFORGE_PF348_TRACE");
   if (opt && !strcmp(opt,"1") && __atomic_fetch_add(&count,1,__ATOMIC_RELAXED)<96)
      fprintf(stderr,"PF351_VARIANT path=%s shader=%u mode=%s key_dual=%u broadcast=%u\n",
              path,shader->id,dual?"dual":"ordinary",
              shader->key.fs.pf351_dual_src,shader->sel->sinfo.pf351_write_all_cbufs);
}
'''
s=replace(s,a,helper+a)
s=replace(s,'bool dual_src_linked = util_blend_state_is_dual(&sub_ctx->blend_state, 0);','bool dual_src_linked = vrend_state.use_gles ? pf351_gles_dual_shader(shader) : util_blend_state_is_dual(&sub_ctx->blend_state, 0);\n      if (vrend_state.use_gles) pf351_trace_variant(shader,"separable",dual_src_linked);')
s=replace(s,'sprog->dual_src_linked = util_blend_state_is_dual(&sub_ctx->blend_state, 0);','sprog->dual_src_linked = vrend_state.use_gles ? pf351_gles_dual_shader(fs) : util_blend_state_is_dual(&sub_ctx->blend_state, 0);\n      if (vrend_state.use_gles) pf351_trace_variant(fs,"combined",sprog->dual_src_linked);')
s=replace(s,'   enum pipe_shader_type type = sel->type;\n\n   if (vrend_state.use_core_profile) {','   enum pipe_shader_type type = sel->type;\n\n   if (vrend_state.use_gles && type == PIPE_SHADER_FRAGMENT)\n      key->fs.pf351_dual_src = sub_ctx->blend_state.rt[0].blend_enable &&\n                                    util_blend_state_is_dual(&sub_ctx->blend_state, 0);\n\n   if (vrend_state.use_core_profile) {')
s=replace(s,'   if (shaders[PIPE_SHADER_FRAGMENT]->current->sel->sinfo.num_outputs <= 1)\n      dual_src = false;','   if (vrend_state.use_gles)\n      dual_src = pf351_gles_dual_shader(fs);\n   else if (shaders[PIPE_SHADER_FRAGMENT]->current->sel->sinfo.num_outputs <= 1)\n      dual_src = false;')
# Include evidence of extension directive and the actual link failure.
s=replace(s,'   glGetProgramiv(program, GL_ATTACHED_SHADERS, &count);','   if (!status) {\n      char log[1024] = {0};\n      glGetProgramInfoLog(program, sizeof(log)-1, NULL, log);\n      fprintf(stderr,"PF351_LINK_ERROR program=%u %.1023s\\n",program,log);\n   }\n   glGetProgramiv(program, GL_ATTACHED_SHADERS, &count);')
s=replace(s,'         if ((strstr(pos, "fsout_c0") || strstr(pos, "fsout_c1")) &&','         if (strstr(pos, "#extension GL_EXT_blend_func_extended"))\n            fprintf(stderr,"PF351_EXTENSION %.200s\\n",pos);\n         if ((strstr(pos, "fsout_c0") || strstr(pos, "fsout_c1")) &&')
assert s.count('} else if (!vrend_state.use_gles && has_feature(feat_dual_src_blend)) {')==2
assert s.count('glBindFragDataLocationIndexedEXT(shader->program_id, 0, 1, "fsout_c1");')==1
assert s.count('glBindFragDataLocationIndexedEXT(fs_id, 0, 1, "fsout_c1");')==1
p.write_text(s)
print("PF351_PLAIN_GLES_LOCATIONS_DUAL_SHADER_VARIANT_KEY")
