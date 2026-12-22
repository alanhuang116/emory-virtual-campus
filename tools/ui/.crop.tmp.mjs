// node .cache/scripts/crop.mjs in.jpg out.png x y w h scale
import sharp from 'sharp'; const [i, o, x, y, w, h, s = 2] = process.argv.slice(2);
await sharp(i).extract({ left: +x, top: +y, width: +w, height: +h }).resize({ width: Math.round(w * s), kernel: 'lanczos3' }).png().toFile(o);
