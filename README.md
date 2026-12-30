# SONEX AI Reel Maker

GitHub Actions-powered AI reel maker starter.

## Setup
1. Enable GitHub Actions.
2. In Settings → Actions → General, set workflow permissions to Read and write.
3. In Settings → Pages, choose GitHub Actions as the deployment source.
4. Submit a reel request using the web app or the Reel Request issue template.

External media services and GitHub usage limits may change. Never commit access tokens or secrets.


## AI image provider
- Preferred provider: Google Gemini image generation (`gemini-3.1-flash-image`).
- Fallback: Pollinations; if both providers fail, the renderer creates a designed fallback scene instead of stopping.
- Add a repository Actions secret named `GEMINI_API_KEY` to enable Gemini. Create the key in Google AI Studio: https://aistudio.google.com/apikey
- The key is used only inside GitHub Actions and is never sent to the browser.

## Render quality checks
Every generated MP4 is checked with ffprobe and a full FFmpeg decode before the GitHub Release is published. The QA report is included in the release assets.
