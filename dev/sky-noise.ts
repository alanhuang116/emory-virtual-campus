// Contact sheet of the cloud noise as the generator makes it (shape and detail slices, weather map, cirrus). window.__bake() returns the packed file as base64.
import * as THREE from 'three';
import { Passes, passMaterial, colorTarget } from '../src/sky/pass.ts';
import { generateNoise, packNoise } from '../tools/sky/noise_gen.ts';
const r = new THREE.WebGLRenderer(); r.setSize(innerWidth, innerHeight); document.body.append(r.domElement); r.outputColorSpace = THREE.LinearSRGBColorSpace;
const passes = new Passes(r), n = generateNoise(passes);
const u = { a: { value: n.shape.texture }, b: { value: n.detail.texture }, c: { value: n.weather.texture }, d: { value: n.cirrus.texture }, s: { value: new THREE.Vector2(innerWidth, innerHeight) } };
passes.draw(passMaterial('view', `uniform sampler3D a, b; uniform sampler2D c, d; uniform vec2 s;
void main(){ vec2 p = gl_FragCoord.xy / s * vec2( 4.0, 2.0 ); vec2 f = fract( p ); int k = int( p.x ) + 4 * int( p.y ); float v = 0.0;
 if ( k == 0 ) v = textureLod( a, vec3( f, 0.3 ), 0.0 ).r; if ( k == 1 ) v = textureLod( a, vec3( f.x, 0.4, f.y ), 0.0 ).r; if ( k == 2 ) v = textureLod( b, vec3( f, 0.3 ), 0.0 ).r; if ( k == 3 ) v = textureLod( d, f, 0.0 ).b;
 if ( k == 4 ) v = textureLod( c, f, 0.0 ).r; if ( k == 5 ) v = textureLod( c, f, 0.0 ).g; if ( k == 6 ) v = textureLod( d, f, 0.0 ).r; if ( k == 7 ) v = textureLod( d, f, 0.0 ).g; outColor = vec4( vec3( v ), 1.0 ); }`, u), null);
const hist = (t: THREE.WebGLRenderTarget, ch: number) => { const b = new Uint8Array(t.width * t.height * 4); r.readRenderTargetPixels(t, 0, 0, t.width, t.height, b); const v: number[] = []; for (let i = ch; i < b.length; i += 4) v.push(b[i] / 255); v.sort((x, y) => x - y); return [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99].map((q) => v[Math.floor(q * (v.length - 1))].toFixed(2)).join(' '); };
const slice = colorTarget(256, 256, { type: THREE.UnsignedByteType }); passes.draw(passMaterial('sl', 'uniform sampler3D a, b; void main(){ vec2 p = gl_FragCoord.xy / 256.0; outColor = vec4( textureLod( a, vec3( p, 0.3 ), 0.0 ).r, textureLod( b, vec3( p, 0.3 ), 0.0 ).r, 0.0, 1.0 ); }', u), slice);
Object.assign(window, { __ready: true, __info: { shape: hist(slice, 0), detail: hist(slice, 1), cumulus: hist(n.weather, 0), stratus: hist(n.weather, 1), height: hist(n.weather, 2), streaks: hist(n.cirrus, 0), veil: hist(n.cirrus, 1), patch: hist(n.cirrus, 2) },
  __bake: async () => { const b = packNoise(r, n); return new Promise<string>((ok) => { const f = new FileReader(); f.onload = () => ok((f.result as string).split(',')[1]); f.readAsDataURL(new Blob([b as unknown as BlobPart])); }); } });
