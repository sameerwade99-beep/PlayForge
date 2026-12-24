#!/usr/bin/env python3
"""Add a bounded, opt-in, read-only link trace to the exact pinned renderer."""
import pathlib
import re
import sys

p = pathlib.Path(sys.argv[1])
s = p.read_text()
assert s.count('PF252A_DUAL_SRC_BLEND_DISABLED') == 1
anchor = re.compile(r'static\s+inline\s+bool\s+has_feature\s*\(\s*enum\s+features_id\s+feature_id\s*\)\s*\{')
assert len(anchor.findall(s)) == 1
calls = list(re.finditer(r'\bglLinkProgram\s*\(', s))
assert calls and all(m.start() > anchor.search(s).start() for m in calls), len(calls)
helper = r'''
/* PF348 fixed diagnostic; no change to caps, output binding or link outcome.
 * Trace only when the caller explicitly opts in. Never clear GL errors.
 * The trace reads a valid active context/program after the original link. */
#include <epoxy/egl.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
static void pf348_trace_link(GLuint program)
{
   static unsigned success_count, failure_count;
   const char *opt = getenv("PLAYFORGE_PF348_TRACE");
   GLint status = 0, count = 0, draw = -1, attach = -1, dual = -1;
   GLint client = -1;
   GLuint shaders[8] = {0};
   GLsizei n = 0;
   unsigned seq;
   glLinkProgram(program);
   if (!opt || strcmp(opt, "1"))
      return;
   glGetProgramiv(program, GL_LINK_STATUS, &status);
   seq = __atomic_fetch_add(status ? &success_count : &failure_count, 1, __ATOMIC_RELAXED);
   if (seq >= 24)
      return;
   int ver = epoxy_gl_version();
   int desktop = epoxy_is_desktop_gl();
   int dual_ext = epoxy_has_gl_extension("GL_EXT_blend_func_extended") ||
                  epoxy_has_gl_extension("GL_ARB_blend_func_extended");
   const GLubyte *gv = glGetString(GL_VERSION);
   const GLubyte *sv = glGetString(GL_SHADING_LANGUAGE_VERSION);
   EGLDisplay display = eglGetCurrentDisplay();
   EGLContext context = eglGetCurrentContext();
   if (display != EGL_NO_DISPLAY && context != EGL_NO_CONTEXT)
      eglQueryContext(display, context, EGL_CONTEXT_CLIENT_VERSION, &client);
   if (ver >= 30) {
      glGetIntegerv(GL_MAX_DRAW_BUFFERS, &draw);
      glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS, &attach);
   }
   if (dual_ext || (desktop && ver >= 33))
      glGetIntegerv(GL_MAX_DUAL_SOURCE_DRAW_BUFFERS, &dual);
   fprintf(stderr, "PF348_LINK seq=%u status=%d program=%u egl_client=%d desktop=%d version=%d draw=%d attach=%d dual_ext=%d dual=%d gl=%.112s glsl=%.96s\n",
           seq, status, program, client, desktop, ver, draw, attach, dual_ext, dual,
           gv ? (const char *)gv : "unknown", sv ? (const char *)sv : "unknown");
   glGetProgramiv(program, GL_ATTACHED_SHADERS, &count);
   glGetAttachedShaders(program, 8, &n, shaders);
   for (GLsizei i = 0; i < n; ++i) {
      GLint type = 0, bytes = 0;
      glGetShaderiv(shaders[i], GL_SHADER_TYPE, &type);
      if (type != GL_FRAGMENT_SHADER)
         continue;
      glGetShaderiv(shaders[i], GL_SHADER_SOURCE_LENGTH, &bytes);
      if (bytes < 1 || bytes > 65536) {
         fprintf(stderr, "PF348_FRAGMENT_SOURCE_OMITTED bytes=%d attached=%d\n", bytes, count);
         continue;
      }
      char *source = malloc((size_t)bytes);
      if (!source)
         continue;
      GLsizei actual = 0;
      glGetShaderSource(shaders[i], bytes, &actual, source);
      /* Only lines mentioning the fixed generated fragment output symbols,
       * and only declarations (not shader code, values or guest data). */
      unsigned lines = 0;
      if (actual < 0 || actual >= bytes) { free(source); continue; }
      char *pos = source, *end = source + actual;
      while (pos < end && lines < 8) {
         char *next = memchr(pos, '\n', (size_t)(end - pos));
         if (!next) next = end;
         char saved = *next;
         *next = '\0';
         if ((strstr(pos, "fsout_c0") || strstr(pos, "fsout_c1")) &&
             (strstr(pos, "out ") || strstr(pos, "layout("))) {
            fprintf(stderr, "PF348_FRAGMENT_DECL %.200s\n", pos);
            ++lines;
         }
         *next = saved;
         pos = next < end ? next + 1 : end;
      }
      if (status && ((desktop && ver >= 30) || (!desktop && ver >= 30))) {
         fprintf(stderr, "PF348_LINK_OUTPUT c0=%d c1=%d\n",
                 glGetFragDataLocation(program, "fsout_c0"),
                 glGetFragDataLocation(program, "fsout_c1"));
      }
      free(source);
   }
   fflush(stderr);
}
'''
s = re.sub(r'\bglLinkProgram\s*\(', 'pf348_trace_link(', s)
s = anchor.sub(lambda m: helper + '\n' + m.group(0), s)
assert s.count('glLinkProgram(program);') == 1
assert s.count('PF252A_DUAL_SRC_BLEND_DISABLED') == 1
assert s.count('pf348_trace_link(') == len(calls) + 1
p.write_text(s)
print(f"PF348_TRACE_SITES={len(calls)} (each retains one original GL link call)")
