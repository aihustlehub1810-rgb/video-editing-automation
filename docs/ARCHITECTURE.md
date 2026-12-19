# How a project moves through Reel

1. The Go bootstrapper embeds app assets. install.py provisions dependencies and auto_media.py plans optional model downloads. launch.py starts the local service.
2. studio.html sends project edits to studio.py. prompts.py handles field instructions. crew.py defines role prompts and localmodel.py handles local inference.
3. master.py combines the plan, footage, graphics and soundtrack. voice_local.py manages profiles and calls native_engine.py. editorial.py provides montage and score routines.
4. Review the rendered version and its proof hash. Inspect publish.py and channels.py when changing delivery. Keep approval tied to the exact reviewed content.

Treat transcripts, uploaded media and generated text as untrusted inputs. Keep API credentials outside prompts. Local projects, voice references and connected accounts belong outside the checkout.
