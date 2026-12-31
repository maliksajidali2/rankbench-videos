Cartoon presenter (RB_STYLE=v3 RB_AVATAR=cartoon). Drawn in code, free, no outside service.
Mouth shapes come from the voice track with viseme-model.bin (@interviewflowai/talking-avatar 0.3.2, MIT, see LICENSE-talking-avatar).
Rebuild after changing src/ (npm i esbuild):
  npx esbuild src/cartoon.ts --bundle --minify --format=iife --outfile=../film/assets/presenter-cartoon.js
  npx esbuild src/vis.ts --bundle --platform=node --format=esm --outfile=visemes.mjs
Landscape only for now; the vertical reel needs its own layout.
