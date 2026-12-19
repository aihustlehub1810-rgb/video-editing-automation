# Video-workflow automation

Reel AI is a Windows x64 video workshop. Give it a brief, review a vertical video, then decide whether to export or schedule the approved version.

> Make a 20-second coffee reel. Start with the grinder, cut to the pour, finish on the cup. Music only. No subtitles.

## Start here

1. Build the installer with [BUILD.md](BUILD.md) or use a trusted copy of Reel-Voice-Setup.exe. Back up your ReelAgencyLocal folder before upgrading.
2. Run setup and keep the console open. First use requires internet and potentially tens of gigabytes of downloads. Check Local engine status before choosing a generation workflow.
3. Open the master prompt, paste the example above and review the proof. Check framing, audio, spelling and rights before approving.

[Windows setup and operating manual](app/README.md) · [Skill directory](docs/SKILLS.md) · [Architecture](docs/ARCHITECTURE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

## Scope

| Area | What runs |
| --- | --- |
| Planning | Local Ollama role prompts, editable briefs and scene planning |
| Editing | FFmpeg, clip selection, graphics, music, subtitles and proof exports |
| Speech | English presets, Urdu Fasih and consent-based English cloning |
| Visuals | Optional local ComfyUI workflows selected by hardware and model availability |
| Delivery | Manual export or supported connected accounts with approval |

Speech and editing can run locally after provisioning. Online stock, model downloads and publishing need network access. Some platforms require developer credentials. Model access, hardware support and redistribution rights vary. See the manual for limitations.

## Development

Run the tests from app using the environment in [BUILD.md](BUILD.md). The manual GitHub workflow checks tests and cross-compilation. It never publishes a release. Windows installation and GPU operation still need device testing.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY.md)
