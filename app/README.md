# Reel Agency with Native Voice Studio for Windows x64

Close the old Reel Local console and back up %USERPROFILE%\ReelAgencyLocal if upgrading. Double-click Reel-Voice-Setup.exe once. Keep the console open while it downloads the components and opens the browser. Run the Reel Local shortcut on future launches. This is an unsigned x64 bootstrap installer. Windows may display security, runtime or permission prompts. No paid API or GPU rental is configured.

## Voice Studio

Open Voice Studio at the top of Reel. The installer automatically downloads three CPU voice packs (roughly 500 MB in addition to the video tools). After setup speech runs on your computer without a paid service. Check Local engine status for missing packs. Run setup again to retry downloads.

Choose one of ten English voices or Fasih for Urdu script. Adjust speed, pitch and pauses. Style presets adjust sound and timing. Preview the script and download WAV, MP3 or SRT. For multiple speakers, start each line with a name in brackets.

    [Studio] Welcome to the mountains.
    [Fasih] پہاڑوں میں خوش آمدید۔

For an English clone, record or upload 4–15 seconds of clean speech with permission. Confirm consent and save a unique name. Test it with a short sentence. Quality varies with the recording. Protect the unencrypted profile files in %USERPROFILE%\ReelAgencyLocal\VoiceLibrary and any backups. Deleting a profile leaves previous exports intact. External VoiceStudio profiles are not imported.

Choose Use in master prompt or refer to a saved profile by writing "use voice Sky" with automatic narration selected. For precise wording supply a script, including Urdu text for Fasih. The master editor fits lines to equal time slots and lowers music during speech. Keep each line short. Choose music only to skip speech. Subtitles are independent. Dubbing replaces the soundtrack on the next render. Review before approval. This workflow does not lip-sync faces or guarantee translation.

### Voice model credits

[Release archives](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models) are listed with SHA-256 checksums in localflows/downloads.json. Speech uses sherpa-onnx, Kokoro English v0.19 (Apache 2.0), Piper ur_PK Fasih medium (MIT model card) and Kyutai Pocket TTS (int8 ONNX conversion by KevinAHM and sherpa-onnx, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Reel uses the downloaded weights as supplied. See each downloaded pack for notices.

## Automatic setup

- Setup detects the processor, RAM, graphics adapters, graphics memory and disk space. It reuses compatible Python 3.14.2 or a newer standard 3.14 patch, FFmpeg and Ollama, or installs them. It tests a local Ollama model before selecting it.
- The installer selects a pinned ComfyUI 0.49.0 Windows portable distribution for recognized NVIDIA, AMD or Intel configurations. Other systems use CPU mode from the CUDA 12.6 package. A failed GPU startup is retried in CPU mode. ComfyUI runs on loopback port 18188, with partner and custom nodes disabled. It starts during setup and on demand for generation.
- Open Local engine status at the top of Projects to see the setup result, selected backend, installed model sets and default. A downloaded model is not proof that it will render on a particular GPU. Clips and ordinary editing are still available when optional components fail. Logs are in %LOCALAPPDATA%\ReelLocal\setup.log and comfy.log. Run the same installer again if downloads were interrupted. Hash-checked completed model files are reused.
- Freefield workflows are embedded. With about 30 GiB free after the core install and 16 GB RAM, setup targets the Z-Image Turbo image pack (about 12 GB). CPU systems default to the graphics renderer for speed. With about 41 GiB free and a recognized GPU reporting at least 8 GB VRAM it also targets Wan 2.1 1.3B video. Wan is an independent open model workflow. Z-Image creates stills. Low-memory systems skip unsuitable packs.
- LTX-2.5 is a separate gated Freefield workflow. Automatic download is attempted only with 48 GB RAM, 24 GB NVIDIA VRAM, 90 GiB available during companion planning and a previously authorized HF_TOKEN environment variable. No token is requested by this app. Without prior authorization, eligible machines use Wan. Freefield models use their respective licenses.
- Allow preferably 55–70 GB free on the Windows application drive for a typical GPU installation, more for large models and media. Expect multi-gigabyte downloads. A small drive can prevent even core setup. This build was compiled and tested on Linux with simulated Windows device and installer tests. The Windows installation and GPU inference are unverified.

## First video

1. Open Projects and enter one brief. Try “Make a warm 12 second invitation to a coffee tasting at North Studio. End with Book your seat.”
2. Optionally add licensed clips. These take priority over other sources. Without clips, you can select local Freefield generation, enable online stock search or use the built-in coffee photos for coffee projects. Other topics fall back to animated typography when media is missing. The included Earthrise film is a manually directed reference, not an example of one-click AI generation.
3. Choose the narrator, subtitle mode, speed and music volume. Optional custom text uses one line per equal-duration narration segment. Use short lines so speech fits. Speech can be sped up automatically. No voice and Off subtitles do not hide the visual design’s title text.
4. Create complete video runs the local model. The 32 roles share one model and run sequentially, which can take several minutes. Many roles write suggestions in Crew. They cannot verify facts, clear rights or authorize posting. Check warnings, footage, sources and caption in Review. The output is initially unapproved.
5. For another aspect ratio use Edit. HD, Full HD and 4K with 24, 25, 30 or 60 fps are manual render settings. Scaling and frame duplication cannot create missing detail. The initial automated proof is portrait 30 fps, 1080 × 1920 for montage or 720 × 1280 for graphics. Check clip framing. Use Fit to retain the whole frame. Re-rendering a proof can lose optional subtitle streams. Enable caption burn-in when needed. Master scenes have graphics and speech baked into their source. Recreate with a new brief for changes to those layers.
6. In Edit import an authorized YouTube URL or local clip. Find highlight proposes a single speech excerpt and replaces the working timeline after confirmation. YouTube may require external runtime components or block downloads. Use local files when necessary.

## Local integrations and limits

- Wikimedia Commons video search and Openverse image search are optional. They send a short search query online and filter for public-domain or CC0 labels and supported media hosts. Downloads are cropped to portrait and cached in Stock. Verify all licenses, subject rights, location and attribution before use. Source records are in Review and sources.json in the ZIP when available. The filter is not legal clearance.
- FFmpeg Skill tools are included under ffkit/scripts, with check.py used in delivery. Some command-line tools require additional dependencies. Cinematic Skill contributes local synthesized transitions and its Python graphics engine. The complete upstream documentary production workflow, arbitrary 3D scenes, full maps and full VFX catalog are not automated.
- The extra editor, explainer and shorts repositories discussed are not installed as standalone programs. Editing, master prompt, transcription, speech, subtitle and highlight functions are native features. MiroFish uses brief export and report import only. No FreeLLMAPI router or paid publishing gateway is included.
- Direct publishing is limited to YouTube and professional Instagram with the credentials described below. Manual links for other networks do not create an account connection. No password entry in Reel. The desktop app has no universal login service.
- Sources and licenses are supplied alongside the components. See ffkit/LICENSE, cinematic/LICENSE, localflows/LICENSE and instagram/LICENSE. Earthrise uses NASA Goddard Scientific Visualization Studio visualizations by Ernie Wright, https://svs.gsfc.nasa.gov/4619/ and https://svs.gsfc.nasa.gov/4593/ with local music and Kokoro narration. This is an independent edit.

### Connections and final approval

Open Connect social accounts on Projects or Review. Use a single operator tab. No social passwords go into this app. Sign in at the provider. Windows DPAPI protects stored connection credentials under your current user in ReelAgencyLocal\Connections. Local removal does not revoke authorization or cancel remote schedules.

- Direct Instagram uses the Publish tab and Meta Page token workflow below.
- Direct YouTube requires a Google Cloud project with YouTube Data API v3 enabled. Configure consent and add your Google account as a test user if applicable. Create OAuth credentials of type Desktop app. Download the JSON file, select it locally, choose Sign in with Google, then Continue on Google. Grant channel read access and upload permission. Return to the app and refresh accounts. Unverified projects may be restricted to private uploads. Verify visibility in YouTube Studio. See https://developers.google.com/identity/protocols/oauth2/native-app and https://developers.google.com/youtube/v3/docs/videos/insert.

In Review watch the latest portrait version, check the caption, refresh accounts and select destinations. For a project rendered before this release, render a new version to record a video digest first. Choose an optional future time on your PC clock. Approve & submit selected posts confirms approval and transfers the MP4 and metadata immediately, including scheduled submissions. Do not also queue the same post in Publish. Submitted does not guarantee publication. Check the destination dashboard for final state and changes. Uploaded schedules run remotely, even if local approval changes later. Manage cancellation with the provider. An attempted upload locks that version for the destination to reduce duplicates. Check provider history before rendering a fresh version to retry. Receipts are stored under Connections.

## Per-box prompts

Open a project and go to Brief → Describe your project. Try "For North Studio, plan a 20-second vertical Reel inviting café owners to a coffee tasting. Use a friendly voice. End with Book your spot." Click Draft with AI or press Ctrl+Enter. Check the suggestions and clear the boxes you do not want. Apply selected updates the project form. Click Save project to persist it. Go to Production for the script and shot list. Crew → Creative instructions adds your direction to the next local team run.

Each project panel has its own prompt. Choose a field from the dropdown, or click Prompt alongside an eligible field. Use the section-wide option to draft related fields together. In Instagram the active workflow determines which draft gets updated. In Review a proposed note still needs Add at playhead. Timed captions must keep their original timestamps. For finance use explicit quantities and rates and check the invoice totals.

Read-only panels and account controls offer guidance. Prompts cannot authorize payments, mark approvals, schedule or publish posts, modify credentials or send messages. The local Ollama model sees the command, relevant editable text and limited project context. Never put private keys, passwords or Page tokens in a prompt. Prompt text is held in the browser during this session. Applied values are included in saved projects. Small models can misinterpret requests. Discard incorrect suggestions or target a single field.

## Autopilot quick start

Close the previous Reel Local window before updating and back up %USERPROFILE%\ReelAgencyLocal. Run Reel-Voice-Setup.exe. The installer reuses the app directory, installs the local editor stack and opens a browser. The external companion apps and a Meta developer app are separate. Use one operator tab.

1. Create a project and describe your goal, facts and audience. Select Edit and import the clips in a single batch. New projects run automatically. Existing projects keep manual mode until you turn on Instagram autopilot. Importing another batch starts another render and supersedes the previous local review links. Leave the app and tab open.
2. The local pipeline uses your Crew settings. It assembles clips, transcribes speech, requests department drafts, prepares Instagram material and forces a portrait review render. The camera footage is not sent to a text model. The model reads excerpts only. The app keeps manual drafts and flags failures. If AI is unavailable it attempts a basic edit using the text and media you supplied. Generated plans can be wrong. Check them before publishing.
3. Instagram lists the drafts and errors. Reel, caption, carousel, story, plan and repurposing are attempted with source material. Voice editing uses the caption. Profile, analytics and conversations require relevant inputs. Add these in their respective workflows before the next run. No engagement or messaging is sent. Approve only a reviewed export.
4. Dispatch handles local review and ZIP handoff. Publish is a separate online feature. Turning on autopilot, approving an edit, releasing a ZIP or importing another clip alone never authorizes a public post.

## Connect Instagram once on Windows

Use Meta's Instagram API with Facebook Login for Business. Link a professional Instagram account to your Facebook Page and configure a Meta app with the required access level. Obtain a valid Page access token through your own Meta app. The relevant permissions include instagram_basic, instagram_content_publish and pages_read_engagement. Depending on the account and app, additional permissions and review may apply. Follow https://developers.facebook.com/documentation/instagram-platform/content-publishing and Meta's access-token instructions. Never paste credentials into chat or project fields.

In Publish paste the Page token into the password field and choose Connect Page. Check the returned username. One Page can be connected at a time. The Windows version uses per-user DPAPI encryption for the stored token. Project data, captions, image URLs, review links and job history are stored separately in local files. Disconnect removes the token and cancels pending jobs across projects. It does not revoke permissions at Meta. Reconnect if the token expires. No automatic account provisioning or credential renewal is included.

## Approve and schedule

For Reels, resolve incoming review notes, approve the latest vertical render and confirm rights to music and footage. For images, supply one to twenty stable public HTTPS JPEG URLs in the exact order, one per line. Check the images yourself. Meta retrieves the URLs at posting time. Changing the image behind an unchanged URL cannot be detected here. Local carousel exports are PNGs. Convert and host JPEG versions separately for online carousels.

Check account, final caption, media, AI disclosure and date in Publish. Choose a local time or leave it empty for immediate posting. Confirm the public post. Only this action queues a job. Keep the app running, PC awake and connected. The local worker checks every ten seconds and starts uploading at the selected time. Meta processing can delay publication. Jobs over 15 minutes late are marked Missed. Changes to the approved caption, linked account or latest video block publication. Changing a project after approval requires cancellation and rebooking. Refresh the queue to see status. Cancellation during processing prevents a final request if it has not already been submitted.

Never blindly repeat a submission. If the final response is lost the queue marks it Verify on Instagram and blocks duplicates. Check the Instagram account before doing anything else. Stopped jobs require investigation and a new approval. No background Windows service is installed.

## Optional integrations

- Film direction uses an adapted 99-entry index from Lemo-Opuscar by Lemomo (LemoLab). Auto uses keyword overlap and defaults to Caption News if nothing matches. The camera footage receives one of 15 family color treatments, with special monochrome film handling. This is reference selection and grading only. No demo films, restricted Markdown guides or 99 animation engines are bundled. See instagram/LEMO-LICENSE.txt.
- Tools → MiroFish exports a text brief. Import the resulting report manually or load a completed report by ID from the local service on port 5001. Up to 6,000 characters are imported. Only a short excerpt is passed to Crew as hypothetical feedback on a future run. MiroFish runs separately and can have external dependencies. https://github.com/666ghj/MiroFish

## Test limits

The build was cross-compiled on Linux and has no Windows signing certificate. Windows installation, Windows credential encryption, third-party service accounts and real publication have not been verified. Tests with simulated Meta responses cover approval, cancellation, changed captions and feedback, duplicate prevention, carousel publication and ambiguous outcomes. Small models sometimes return incomplete drafts. The browser test exercised automatic import and review without a live Meta connection.

## Hardware selection

The installer checks RAM, free memory, CPU threads, GPU information when available, free disk space and a short local model response. The selection is a practical speed and capacity estimate. It does not benchmark every available model. Other applications using memory during setup can affect the result. NVIDIA free memory is preferred if reported, then available dedicated graphics memory information. Unsupported graphics cards can fall back to CPU.

- Qwen2.5 14B starts at 30 GiB usable RAM, 13 GiB free, and either 12 GiB graphics memory or 16 logical processors.
- 7B starts at 14 GiB RAM, 6 GiB free and 6 GiB graphics memory. A CPU with at least 8 threads and 9 GiB free RAM also qualifies at 14 GiB total.
- 1.5B starts at 7 GiB RAM with 3 GiB free.
- 0.5B is the fallback for smaller systems with at least 3.5 GiB usable RAM. Expect lower text quality and slower editing on limited hardware.

A failed download, insufficient free disk space, invalid model response or measured generation rate below 3 tokens per second can trigger a smaller candidate. There is no speed threshold on the smallest model. Fallback downloads can leave unused models in the Ollama cache. Local setup does not upload project files. All 32 roles use the selected model. Whisper tiny handles offline transcription.

## After setup

The agency opens in the browser automatically. Use the Reel Local shortcut on the desktop or Start menu for subsequent launches. Keep its console open. Close with Ctrl+C after saving. If the browser does not open, use the private URL printed in the terminal. Keep that URL private. The app folder is %LOCALAPPDATA%\ReelLocal. Open system.json there to inspect the detected specs and chosen model. For setup failures, review setup.log and rerun the original installer after closing the app. Do not run two copies. Rerunning setup may change the model.

Project files are separate in %USERPROFILE%\ReelAgencyLocal. The installer reuses this folder and does not import earlier online editions. To remove the local app, close it and remove its application folder and shortcuts. Keep the project folder and model cache unless you are sure they are no longer needed. Shared tools are left intact.

## Run a commission

- Create a project. Enter the client, scope, audience, campaign objective, dates, brand and color. Save before closing. The Projects desk shows existing work. One operator tab is supported.
- In Edit select trusted local videos. Imports append full clips. Remove the full row before adding a shorter cut using the player and In/Out buttons. Reorder rows with arrows. Choose portrait, landscape and/or square. The default is centered crop. Fit preserves the complete frame with black bars. Set a short opening title, closing text or optional cube.
- In Crew select all 32 roles, transcription and automatic render. Optional silence removal is best for dialogue. Optional AI cut selection can remove clips. Leave that option off to keep every cut. Save a render before changing an important sequence. Click Run production. Follow the department progress at the top. The run saves a completed edit automatically. Small CPU-only computers can take several minutes. Runs with more than 60 AI cuts need to be split.
- Ollama runs 32 prompts in sequence using one shared local model. Account manager reviews requirements. Creative director drafts a script. Producer plans shots. Editor proposes numbered cuts. Motion designer proposes title text. Caption editor flags possible errors. Social strategist drafts copy. Finance coordinator compares fees and scope. Quality lead suggests checks. Delivery manager drafts a handoff. The roles see limited brief text, fees, cut durations and speech excerpts, not video frames. Existing creative fields are preserved. Proposals may be inaccurate. Confirm names, numbers, translations, brand claims and final framing.
- Captions use assembled-sequence seconds. Each line contains a start time, end time and text, for example 0.5 2.8 Welcome. Check the transcription manually. Re-transcribing replaces edits. Disable burning for SRT only. After corrections use Edit → Render version to keep the corrected text.
- Review your render and add timestamped revision notes. Restoring settings keeps current billing and client details. New versions revoke previous local review links and clear their pending Outbox jobs. Files already exported remain on disk.
- Finance accepts lines such as 2 | 2500 | Short edit. Currency defaults to PKR. Print estimates and invoices through your browser. Enter actual payments yourself. There is no connection to a bank or card processor. No money is transferred.
- Dispatch creates separate local links for team and client review on the same machine. Open the client link in a separate browser profile for in-person review. Each link lasts seven days. Whoever holds the client link can approve with a typed name. This is a local record, not identity verification. Before release the reviewer gets a smaller watermarked preview. Sync feedback to import comments and resolve them in Review.
- Release manually after approval or enable automatic release for an invoice. The latter checks for client portal approval and a saved balance of zero or less every 15 seconds while running. New feedback disables automatic release and clears pending export jobs. Manual release and export require payment only if the payment gate is selected. The release makes the ZIP available to both local links. No file is sent to anyone automatically.
- Choose a platform label, approved format, caption and local time to queue a ZIP in Outbox. Leave the time empty to prepare it immediately. A scheduled job runs when the app is running or after restarting. Sync feedback refreshes the list. Each ZIP holds the selected video, cover, post text and optional SRT. Uploading to a social network is a separate online action.

## Local operation

Projects live under %USERPROFILE%\ReelAgencyLocal on Windows or ~/ReelAgencyLocal elsewhere. Back up that whole directory with the app closed. It contains client details, media copies, invoices, link tokens and exports. It is not encrypted by the application. The editor binds to a random loopback port, the review service to 127.0.0.1:8816 and the dedicated Ollama server to 127.0.0.1:11487. Keep those ports private. Do not forward them. If already in use, shut down the earlier instance. The app ignores system HTTP proxies for Ollama and limits selection to local Qwen2.5 tags. Use the CLI from a trusted installation. The Ollama desktop application's own settings are independent of this app.

The selected model is saved by setup. For optional Whisper base transcription use the commands below in Command Prompt after closing the app. Internet is needed for the extra model.

    cd /d "%LOCALAPPDATA%\ReelLocal"
    venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('base',device='cpu',compute_type='int8')"

## Sources and licenses

The application source is supplied under the MIT license. Third-party tools and models keep their own terms. Review distribution requirements before bundling third-party binaries. The Windows dependency manifest pins exact hashes for standard 64-bit CPython 3.14.

- Ollama CLI and server https://github.com/ollama/ollama
- Local-only option https://docs.ollama.com/faq
- Qwen2.5 1.5B Instruct https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
- Whisper https://github.com/openai/whisper
- faster-whisper https://github.com/SYSTRAN/faster-whisper
- FFmpeg https://ffmpeg.org/legal.html
- Python https://www.python.org/downloads/release/python-3142/

## Instagram edition

Close Reel Local before running the new installer. It uses the same installation directory and project folder. Back up your projects first. Open a project and choose Instagram. The source package includes the original MIT-licensed skills, six Python tools, data and voice template from Jake Schincariol at https://github.com/Jakeschincariol/instagram-agent-skill, revision d03c56bb598be770c60b201f94237e5d1a4268a6. See instagram/LICENSE. No Claude subscription, Instagram login or API key is used.

Choose from 13 workflows. Write a brief, import text or use the project script, transcript or publishing copy. Enter the voice guidance once per project. Draft with Ollama applies the selected guide to your input. Review generated content for factual errors. Text inputs to the model use the first 4,200 characters and short project excerpts. Split long transcripts for better coverage. Drafts and check results are saved separately per workflow. Export workbook includes all current drafts, including private replies and DMs. Review before sharing.

- Reels can generate three scored openings, a script and on-screen text. Paste one opening per line to score alternatives directly. Time script estimates spoken duration. Crew can also run Instagram checks automatically at production time.
- Caption checks, voice editing, hook scoring, timing and profile scoring work without a language model. The style scores are heuristics. The profile rubric requires you to tick the criteria you verified. The 125-character preview is an estimate.
- Carousel drafts contain six slides. For custom slides, enter one per line and prepare, edit and export up to 20 portrait PNGs as a ZIP. The browser draws the slides at 1080 by 1350.
- Viral research uses imported CSV or TSV rows with account,views,hook and optional median,followers. Post audit also requires reach,sends. Use full integers and quote CSV fields containing commas. Provide account medians for reliable comparisons. The fallback uses each account's sample median or labels a followers comparison. No live scraping takes place.
- Stories, plans, comments, replies, DM sequences and repurposing generate editable drafts only. Review and Publish have separate explicit posting controls. Use as Instagram copy sets the publishing destination to Instagram. Render a new version to include changed text in the delivery package. Dispatch creates local Outbox ZIPs.
