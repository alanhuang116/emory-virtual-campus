/** Every file under public/assets/ in a published build: size in bytes and content hash. Empty while developing. */
declare module 'virtual:assets' { const files: Record<string, [size: number, hash: string, unpacked?: number]>; export default files; }
