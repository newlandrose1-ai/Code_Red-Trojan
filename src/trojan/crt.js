// The glass. Takes the flat picture and shows it on a curved, glowing tube.
// curve() is shared with the touch code, so a finger lands on what it looks like it is touching.
export const CURVE = 0.026;
export function curve(u, v, k = CURVE) { // 0..1 on the glass to 0..1 on the flat picture
  const x = u * 2 - 1, y = v * 2 - 1;
  return [(x * (1 + k * y * y) * (1 + k * 0.1)) / 2 + 0.5, (y * (1 + k * 0.62 * x * x)) / 2 + 0.5];
}
const VERT = "attribute vec2 p;varying vec2 uv;void main(){uv=p*.5+.5;uv.y=1.-uv.y;gl_Position=vec4(p,0.,1.);}";
const FRAG = `precision mediump float;varying vec2 uv;uniform sampler2D t;uniform vec2 size;uniform float time,split,wobble,glow,power,lines,calm,bend;
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){
  vec2 q=uv*2.-1.;
  vec2 c=vec2(q.x*(1.+bend*q.y*q.y)*(1.+bend*.1),q.y*(1.+bend*.62*q.x*q.x));
  c.y/=max(power,.004);
  c.x+=wobble*sin(c.y*9.+time*38.)*.05;
  vec2 s=c*.5+.5;
  vec2 edge=smoothstep(vec2(0.),vec2(.006,.003),s)*smoothstep(vec2(0.),vec2(.006,.003),1.-s);
  float inside=edge.x*edge.y;
  float d=split*(.6+dot(c,c));
  vec3 col=vec3(texture2D(t,s+vec2(d,0.)).r,texture2D(t,s).g,texture2D(t,s-vec2(d,0.)).b);
#ifndef LITE
  vec2 px=1./size;vec3 b=vec3(0.);
  b+=texture2D(t,s+px*vec2(5.,0.)).rgb+texture2D(t,s-px*vec2(5.,0.)).rgb+texture2D(t,s+px*vec2(0.,5.)).rgb+texture2D(t,s-px*vec2(0.,5.)).rgb;
  b+=texture2D(t,s+px*vec2(9.,9.)).rgb+texture2D(t,s-px*vec2(9.,9.)).rgb+texture2D(t,s+px*vec2(9.,-9.)).rgb+texture2D(t,s-px*vec2(9.,-9.)).rgb;
  col+=(b*b*(.014+glow*.02)+b*(.022+glow*.03))*(1.-calm*.65);
#else
  col*=1.1+glow*.18;
#endif
  // In play the colours sit in the glass like a composite signal instead of popping off it.
  col=mix(col,dot(col,vec3(.3,.59,.11))*vec3(1.04,1.02,.92),calm*.2);
  float line=.5+.5*sin(s.y*size.y*3.14159/2.);
  col*=1.-lines*(.26*line)*(1.-calm*.45);
  col*=1.+lines*.05*sin(s.y*5.-time*1.6);
#ifndef LITE
  col+=lines*(rnd(uv+fract(time))-.5)*.035*(1.-calm*.6);
#endif
  col+=vec3(.006,.02,.012)*(1.-calm*.7);
  float v=dot(q*vec2(.72,.66),q*vec2(.72,.66));col*=1.-v*.42*(1.-calm*.55);
  vec2 g=uv-vec2(.24,.1);col+=vec3(.5,.8,.66)*.05*smoothstep(.34,0.,length(g*vec2(1.,2.4)));
  col+=(1.-power)*vec3(.7,1.,.85)*inside*.5;
  gl_FragColor=vec4(col*inside,1.);
}`;
export class Tube {
  // Phones can take the graphics away when you switch apps. changed() is called when they go and when they come back.
  changed() {}
  // off: show the flat picture instead. lite: the same glass without the soft glow and grain, which cost the most.
  get live() { return this.ok && !this.off; }
  set(off, lite) { const redo = this.lite !== lite; this.off = off; this.lite = lite; if (redo && this.ok && !off) this.build(); this.changed(); }
  constructor(screen, flat) {
    this.screen = screen; this.flat = flat; this.ok = false; this.off = false; this.lite = false;
    const gl = this.gl = screen.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
    if (!gl) return;
    screen.addEventListener("webglcontextlost", e => { e.preventDefault(); this.ok = false; this.changed(); });
    screen.addEventListener("webglcontextrestored", () => { try { this.build(); } catch { this.ok = false; } this.changed(); });
    this.build();
  }
  build() {
    const gl = this.gl, sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s; };
    const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, (this.lite ? "#define LITE\n" : "") + FRAG)); gl.linkProgram(p); gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const at = gl.getAttribLocation(p, "p"); gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    this.at = Object.fromEntries(["size", "time", "split", "wobble", "glow", "power", "lines", "calm", "bend"].map(n => [n, gl.getUniformLocation(p, n)]));
    this.ok = true;
  }
  show(fx, cssHeight) {
    if (!this.live) return;
    const gl = this.gl, { at, flat, screen } = this;
    gl.viewport(0, 0, screen.width, screen.height);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, flat);
    gl.uniform2f(at.size, cssHeight * flat.width / flat.height, cssHeight);
    for (const k of ["time", "split", "wobble", "glow", "power", "lines", "calm", "bend"]) gl.uniform1f(at[k], fx[k]);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}
