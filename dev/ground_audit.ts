// The walking test of dev/audit.ts on the ground that is not published yet.
//   node tools/shot.mjs --page dev/ground_audit.html --query "stage=1&pieces=1" --eval "window.__audit" --timeout 170
await import('./ground_stage.ts'); await import('./audit.ts'); export {};
