// Voxel Bouquet - WebGL2 renderer (same shading as the desktop version)
import { studMesh, rotY } from "./geometry.js";

const COMMON = `
precision highp float;
precision highp sampler2DShadow;
uniform vec3 u_cam;
uniform vec3 u_key_dir;
uniform vec3 u_fill_dir;
uniform vec3 u_rim_dir;
uniform sampler2DShadow u_shadow;
uniform int u_use_shadow;
uniform float u_shadow_texel;

float shadow_at(vec4 lp) {
  if (u_use_shadow == 0) return 1.0;
  vec3 p = lp.xyz / lp.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float s = 0.0;
  for (int x = -1; x <= 1; x++)
    for (int y = -1; y <= 1; y++)
      s += texture(u_shadow, vec3(p.xy + vec2(x, y) * u_shadow_texel * 1.5, p.z - 0.0015));
  return s / 9.0;
}
vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
vec3 plastic(vec3 albedo, vec3 N, vec3 P, float ao, float sh) {
  vec3 V = normalize(u_cam - P);
  vec3 L = normalize(u_key_dir);
  vec3 H = normalize(L + V);
  float nl = max(dot(N, L), 0.0);
  float ndv = max(dot(N, V), 0.0);
  vec3 key = vec3(1.00, 0.96, 0.92) * 2.3 * nl * sh;
  vec3 fill = vec3(0.86, 0.88, 1.0) * 0.55 * max(dot(N, normalize(u_fill_dir)), 0.0);
  vec3 rimc = vec3(1.0, 0.72, 0.80) * 0.9 * max(dot(N, normalize(u_rim_dir)), 0.0) * pow(1.0 - ndv, 1.6);
  float hemi = N.y * 0.5 + 0.5;
  vec3 amb = mix(vec3(0.07, 0.05, 0.06), vec3(0.30, 0.28, 0.30), hemi);
  float aoT = mix(0.28, 1.0, ao);
  vec3 col = albedo * ((key + fill) * mix(0.55, 1.0, aoT) + amb * aoT) + albedo * rimc;
  float fres = 0.04 + 0.96 * pow(1.0 - ndv, 5.0);
  float spec = pow(max(dot(N, H), 0.0), 90.0) * 1.6 + pow(max(dot(N, H), 0.0), 18.0) * 0.12;
  col += vec3(1.0, 0.97, 0.94) * spec * sh * mix(0.6, 1.0, aoT);
  vec3 R = reflect(-V, N);
  float box = smoothstep(0.35, 0.75, R.y) * smoothstep(1.0, 0.2, abs(R.x + 0.3));
  col += vec3(0.9, 0.86, 0.88) * box * fres * 0.9 * aoT;
  return col;
}
`;

const MESH_VS = `#version 300 es
in vec3 in_pos; in vec3 in_nrm; in vec3 in_col; in float in_ao; in vec2 in_uv; in vec4 in_seam;
uniform mat4 u_model; uniform mat4 u_vp; uniform mat4 u_light;
out vec3 v_pos; out vec3 v_nrm; out vec3 v_col; out float v_ao; out vec2 v_uv; out vec4 v_seam; out vec4 v_lp;
void main() {
  vec4 wp = u_model * vec4(in_pos, 1.0);
  vec3 n = mat3(u_model) * in_nrm;
  v_pos = wp.xyz; v_nrm = n; v_col = in_col; v_ao = in_ao; v_uv = in_uv; v_seam = in_seam;
  v_lp = u_light * vec4(wp.xyz + n * 0.12, 1.0);
  gl_Position = u_vp * wp;
}`;

const MESH_FS = `#version 300 es
${COMMON}
in vec3 v_pos; in vec3 v_nrm; in vec3 v_col; in float v_ao; in vec2 v_uv; in vec4 v_seam; in vec4 v_lp;
out vec4 f_color;
void main() {
  vec3 N = normalize(v_nrm);
  float d = 1.0;
  if (v_seam.x > 0.5) d = min(d, v_uv.x);
  if (v_seam.y > 0.5) d = min(d, 1.0 - v_uv.x);
  if (v_seam.z > 0.5) d = min(d, v_uv.y);
  if (v_seam.w > 0.5) d = min(d, 1.0 - v_uv.y);
  float seam = 1.0 - smoothstep(0.018, 0.05, d);
  float bevel = smoothstep(0.05, 0.075, d) * (1.0 - smoothstep(0.075, 0.13, d));
  float sh = shadow_at(v_lp);
  vec3 c = plastic(v_col, N, v_pos, v_ao, sh);
  c *= 1.0 - 0.62 * seam;
  c += v_col * bevel * 0.10;
  c = aces(c * 0.95);
  f_color = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}`;

const STUD_VS = `#version 300 es
in vec3 in_pos; in vec3 in_nrm; in vec3 in_ipos; in vec3 in_icol;
uniform mat4 u_model; uniform mat4 u_vp; uniform mat4 u_light; uniform float u_scale;
out vec3 v_pos; out vec3 v_nrm; out vec3 v_col; out float v_h; out vec4 v_lp;
void main() {
  vec4 wp = u_model * vec4(in_ipos + in_pos * u_scale, 1.0);
  vec3 n = mat3(u_model) * in_nrm;
  v_pos = wp.xyz; v_nrm = n; v_col = in_icol; v_h = in_pos.y / 0.2;
  v_lp = u_light * vec4(wp.xyz + n * 0.06, 1.0);
  gl_Position = u_vp * wp;
}`;

const STUD_FS = `#version 300 es
${COMMON}
in vec3 v_pos; in vec3 v_nrm; in vec3 v_col; in float v_h; in vec4 v_lp;
out vec4 f_color;
void main() {
  vec3 N = normalize(v_nrm);
  float sh = shadow_at(v_lp);
  float ao = mix(0.55, 1.0, clamp(v_h * 1.4, 0.0, 1.0));
  vec3 c = plastic(v_col, N, v_pos, ao, sh);
  c = aces(c * 0.95);
  f_color = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}`;

const DEPTH_VS = `#version 300 es
in vec3 in_pos;
uniform mat4 u_model; uniform mat4 u_light;
void main() { gl_Position = u_light * u_model * vec4(in_pos, 1.0); }`;
const DEPTH_STUD_VS = `#version 300 es
in vec3 in_pos; in vec3 in_ipos;
uniform mat4 u_model; uniform mat4 u_light; uniform float u_scale;
void main() { gl_Position = u_light * u_model * vec4(in_ipos + in_pos * u_scale, 1.0); }`;
const DEPTH_FS = `#version 300 es
precision mediump float;
void main() {}`;

// ------------------------------------------------------------ 4x4 (row-major)
export const M4 = {
  eye() { return [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; },
  mul(a, b) {
    const o = new Array(16).fill(0);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++)
        for (let k = 0; k < 4; k++) o[i * 4 + j] += a[i * 4 + k] * b[k * 4 + j];
    return o;
  },
  translate(p) { const m = M4.eye(); m[3] = p[0]; m[7] = p[1]; m[11] = p[2]; return m; },
  scale(s) { const m = M4.eye(); m[0] = m[5] = m[10] = s; return m; },
  rotZ(a) { const c = Math.cos(a), s = Math.sin(a), m = M4.eye(); m[0] = c; m[1] = -s; m[4] = s; m[5] = c; return m; },
  rotX(a) { const c = Math.cos(a), s = Math.sin(a), m = M4.eye(); m[5] = c; m[6] = -s; m[9] = s; m[10] = c; return m; },
  perspective(fovy, aspect, near, far) {
    const f = 1 / Math.tan((fovy * Math.PI) / 360), m = new Array(16).fill(0);
    m[0] = f / aspect; m[5] = f; m[10] = (far + near) / (near - far); m[11] = (2 * far * near) / (near - far); m[14] = -1;
    return m;
  },
  ortho(l, r, b, t, n, f) {
    const m = M4.eye();
    m[0] = 2 / (r - l); m[5] = 2 / (t - b); m[10] = -2 / (f - n);
    m[3] = -(r + l) / (r - l); m[7] = -(t + b) / (t - b); m[11] = -(f + n) / (f - n);
    return m;
  },
  lookAt(eye, tgt, up = [0, 1, 0]) {
    const f = norm3(sub3(tgt, eye)), s = norm3(cross3(f, up)), u = cross3(s, f), m = M4.eye();
    m[0] = s[0]; m[1] = s[1]; m[2] = s[2];
    m[4] = u[0]; m[5] = u[1]; m[6] = u[2];
    m[8] = -f[0]; m[9] = -f[1]; m[10] = -f[2];
    m[3] = -(s[0] * eye[0] + s[1] * eye[1] + s[2] * eye[2]);
    m[7] = -(u[0] * eye[0] + u[1] * eye[1] + u[2] * eye[2]);
    m[11] = f[0] * eye[0] + f[1] * eye[1] + f[2] * eye[2];
    return m;
  },
};
const sub3 = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm3 = (a) => { const n = Math.hypot(...a) || 1; return [a[0] / n, a[1] / n, a[2] / n]; };

export class Renderer {
  constructor(canvas, opts = {}) {
    const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
    if (!gl) throw new Error("WebGL2 is not available");
    this.gl = gl;
    this.canvas = canvas;
    this.shadowSize = opts.shadowSize || 2048;
    this.progMesh = this.program(MESH_VS, MESH_FS);
    this.progStud = this.program(STUD_VS, STUD_FS);
    this.progDepth = this.program(DEPTH_VS, DEPTH_FS);
    this.progDStud = this.program(DEPTH_STUD_VS, DEPTH_FS);
    const sm = studMesh();
    this.studVerts = sm.length / 6;
    this.studVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.studVbo);
    gl.bufferData(gl.ARRAY_BUFFER, sm, gl.STATIC_DRAW);
    this.parts = {};
    // shadow map
    this.shadowTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.shadowTex);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, this.shadowSize, this.shadowSize);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
    this.shadowFbo = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.shadowTex, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  program(vs, fs) {
    const gl = this.gl;
    const sh = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, vs));
    gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    const uni = {};
    for (let i = 0; i < n; i++) {
      const info = gl.getActiveUniform(p, i);
      uni[info.name] = gl.getUniformLocation(p, info.name);
    }
    const att = {};
    const na = gl.getProgramParameter(p, gl.ACTIVE_ATTRIBUTES);
    for (let i = 0; i < na; i++) {
      const info = gl.getActiveAttrib(p, i);
      att[info.name] = gl.getAttribLocation(p, info.name);
    }
    return { p, uni, att };
  }

  setPart(name, mesh) {
    const gl = this.gl;
    const old = this.parts[name];
    if (old) old.res.forEach((r) => (r.vao ? gl.deleteVertexArray(r.vao) : gl.deleteBuffer(r)));
    const vbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.V, gl.STATIC_DRAW);
    const ibo = gl.createBuffer();
    const mk = (prog, attrs) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      for (const [nm, size, off] of attrs) {
        const loc = prog.att[nm];
        if (loc === undefined || loc < 0) continue;
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 64, off * 4);
      }
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
      gl.bindVertexArray(null);
      return vao;
    };
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.I, gl.STATIC_DRAW);
    const vao = mk(this.progMesh, [["in_pos", 3, 0], ["in_nrm", 3, 3], ["in_col", 3, 6], ["in_ao", 1, 9], ["in_uv", 2, 10], ["in_seam", 4, 12]]);
    const dvao = mk(this.progDepth, [["in_pos", 3, 0]]);
    const part = { vao, dvao, count: mesh.I.length, nStuds: mesh.nStuds, scale: mesh.scale, res: [{ vao }, { vao: dvao }, vbo, ibo] };
    if (mesh.nStuds) {
      const ib = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, ib);
      gl.bufferData(gl.ARRAY_BUFFER, mesh.S, gl.STATIC_DRAW);
      const mkStud = (prog, withCol) => {
        const v = gl.createVertexArray();
        gl.bindVertexArray(v);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.studVbo);
        const a = prog.att;
        gl.enableVertexAttribArray(a.in_pos);
        gl.vertexAttribPointer(a.in_pos, 3, gl.FLOAT, false, 24, 0);
        if (withCol) {
          gl.enableVertexAttribArray(a.in_nrm);
          gl.vertexAttribPointer(a.in_nrm, 3, gl.FLOAT, false, 24, 12);
        }
        gl.bindBuffer(gl.ARRAY_BUFFER, ib);
        gl.enableVertexAttribArray(a.in_ipos);
        gl.vertexAttribPointer(a.in_ipos, 3, gl.FLOAT, false, 24, 0);
        gl.vertexAttribDivisor(a.in_ipos, 1);
        if (withCol) {
          gl.enableVertexAttribArray(a.in_icol);
          gl.vertexAttribPointer(a.in_icol, 3, gl.FLOAT, false, 24, 12);
          gl.vertexAttribDivisor(a.in_icol, 1);
        }
        gl.bindVertexArray(null);
        return v;
      };
      part.svao = mkStud(this.progStud, true);
      part.sdvao = mkStud(this.progDStud, false);
      part.res.push({ vao: part.svao }, { vao: part.sdvao }, ib);
    }
    this.parts[name] = part;
  }

  render(o) {
    // o: { width, height, yaw, pitchDeg, zoom, focus, distMul, partModels, shadows, view, shiftX, shiftY }
    const gl = this.gl;
    const v = o.view;
    const c = v.center;
    const R = rotY(o.yaw);
    const Rc = [R[0][0] * c[0] + R[0][1] * c[1] + R[0][2] * c[2], R[1][0] * c[0] + R[1][1] * c[1] + R[1][2] * c[2], R[2][0] * c[0] + R[2][1] * c[1] + R[2][2] * c[2]];
    const model = [R[0][0], R[0][1], R[0][2], -Rc[0], R[1][0], R[1][1], R[1][2], -Rc[1], R[2][0], R[2][1], R[2][2], -Rc[2], 0, 0, 0, 1];
    const el = ((14 + o.pitchDeg) * Math.PI) / 180;
    const aspect = o.width / Math.max(o.height, 1);
    const fit = Math.max(1, v.width / 0.82 / aspect / (v.height / 0.7));
    const dist = (v.camDist * fit * o.distMul) / o.zoom;
    const tgt = o.focus;
    const eye = [tgt[0], tgt[1] + dist * Math.sin(el), tgt[2] + dist * Math.cos(el)];
    const shift = M4.eye();
    shift[3] = o.shiftX || 0;
    shift[7] = o.shiftY || 0;
    const vp = M4.mul(shift, M4.mul(M4.perspective(30, aspect, Math.max(1, dist - 140), dist + 180), M4.lookAt(eye, tgt)));
    const key = norm3([-0.55, 0.8, 0.62]);
    const lr = v.radius * 1.08;
    const light = M4.mul(M4.ortho(-lr, lr, -lr, lr, 1, 4 * lr), M4.lookAt(key.map((k) => k * 2 * lr), [0, 0, 0]));
    const names = Object.keys(o.partModels).filter((n) => o.partModels[n] && this.parts[n]);
    const set = (prog, u) => {
      for (const [k, val] of Object.entries(u)) {
        const loc = prog.uni[k];
        if (loc === undefined) continue;
        if (Array.isArray(val) && val.length === 16) gl.uniformMatrix4fv(loc, true, val);
        else if (Array.isArray(val) && val.length === 3) gl.uniform3fv(loc, val);
        else if (k === "u_shadow" || k === "u_use_shadow") gl.uniform1i(loc, val);
        else gl.uniform1f(loc, val);
      }
    };
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    if (o.shadows) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo);
      gl.viewport(0, 0, this.shadowSize, this.shadowSize);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      for (const n of names) {
        const p = this.parts[n];
        const m = M4.mul(model, o.partModels[n]);
        gl.useProgram(this.progDepth.p);
        set(this.progDepth, { u_model: m, u_light: light });
        gl.bindVertexArray(p.dvao);
        gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, 0);
        if (p.nStuds) {
          gl.useProgram(this.progDStud.p);
          set(this.progDStud, { u_model: m, u_light: light, u_scale: p.scale });
          gl.bindVertexArray(p.sdvao);
          gl.drawArraysInstanced(gl.TRIANGLES, 0, this.studVerts, p.nStuds);
        }
      }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, o.width, o.height);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.shadowTex);
    const common = {
      u_cam: eye, u_key_dir: key, u_fill_dir: norm3([0.9, 0.25, 0.45]), u_rim_dir: norm3([0.2, 0.45, -1.0]),
      u_shadow: 0, u_use_shadow: o.shadows ? 1 : 0, u_shadow_texel: 1 / this.shadowSize, u_vp: vp, u_light: light,
    };
    for (const n of names) {
      const p = this.parts[n];
      const m = M4.mul(model, o.partModels[n]);
      gl.useProgram(this.progMesh.p);
      set(this.progMesh, { ...common, u_model: m });
      gl.bindVertexArray(p.vao);
      gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, 0);
      if (p.nStuds) {
        gl.useProgram(this.progStud.p);
        set(this.progStud, { ...common, u_model: m, u_scale: p.scale });
        gl.bindVertexArray(p.svao);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, this.studVerts, p.nStuds);
      }
    }
    gl.bindVertexArray(null);
  }
}
