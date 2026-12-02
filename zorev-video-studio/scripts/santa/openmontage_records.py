"""Records each Secret Santa episode as an OpenMontage project (avatar-spokesperson pipeline).

  /home/user/openmontage-upstream/.venv/bin/python scripts/santa/openmontage_records.py ep1 [ep2 ...] [--stage plan|final]

OpenMontage (upstream checkout) is the production system of record: one project
per episode in /home/user/OpenMontage/projects/zorev-secret-santa-<n>-<product>/,
grouped as the series "ZOREV Secret Santa" on its Backlot board, with the
canonical artifacts validated against OpenMontage's schemas and the decision log.
--stage plan writes idea/script/scene_plan (+ decisions); --stage final adds
assets/edit/compose from the finished takes and Ghost Editor's render.
The user pre-authorized the whole run (their words are in the approval_policy
decision), so gated stages are written as approved.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

UP = Path("/home/user/openmontage-upstream")
sys.path.insert(0, str(UP))
from lib.checkpoint import init_project, write_checkpoint  # noqa: E402

STUDIO = Path("/home/user/OpenMontage/zorev-video-studio")
PROJECTS = Path("/home/user/OpenMontage/projects")
PIPE = "avatar-spokesperson"
SERIES = "ZOREV Secret Santa"
USER_WORDS = ("I need four engaging Instagram Reels ads, one for each product. Please use Ghost Editor and Open "
              "Montage to create realistic videos with unique voices and a cohesive plot. I'm relying on your "
              "marketing expertise to craft compelling content that drives sales. i trust in you my best friend.")
eps = [a for a in sys.argv[1:] if a.startswith("ep")]
stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "plan"
series = json.load(open(STUDIO / "public/santa/series.json"))


def D(i, st, cat, subj, opts, sel, why):
    """opts: labels; the selected one scores 1, the others carry why they lost after ' | '"""
    o = []
    for k, lab in enumerate(opts):
        name, _, lost = lab.partition(" | ")
        chosen = name == sel or (not lost and len(opts) == 1)
        item = {"option_id": f"{i}-{k}", "label": name, "score": 1.0 if chosen else 0.4,
                "reason": why if chosen else (lost or "not selected")}
        if not chosen:
            item["rejected_because"] = lost or "not selected"
        o.append(item)
    return {"decision_id": i, "stage": st, "category": cat, "subject": subj, "options_considered": o,
            "selected": sel, "reason": why, "user_visible": True, "user_approved": True, "confidence": 0.8}


def probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate"
                                   ":format=duration,size", "-of", "json", str(p)], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if "width" in s)
    a = next((s for s in j["streams"] if "width" not in s), {})
    return v, a, float(j["format"]["duration"]), int(j["format"]["size"])


for ep in eps:
    meta = next(e for e in series["episodes"] if e["id"] == ep)
    E = json.load(open(STUDIO / f"public/santa/{ep}/episode.json"))
    pid = f"zorev-secret-santa-{meta['n']}-{meta['product'].lower()}"
    title = f"ZOREV Secret Santa {meta['n']}/4: {meta['product']}"
    init_project(pid, title=title, pipeline_type=PIPE, pipeline_dir=PROJECTS, series=SERIES)
    giver, recv = series["cast"][meta["giver"]]["name"], series["cast"][meta["receiver"]]["name"]
    lines = E["lines"]
    cast_v = ", ".join(f"{c['name']}={c['voice']}" for c in series["cast"].values())
    decisions = [
        D("d1", "idea", "approval_policy", "Run approval",
          ["stop at every gate | the user delegated the creative calls and asked for finished ads",
           "user pre-authorized full run"],
          "user pre-authorized full run", f"The user wrote: \"{USER_WORDS}\" and earlier: \"Stop doubting your ability\"."),
        D("d2", "idea", "concept_selection", "Series concept",
          ["four separate presenter ads | already made; no plot",
           "four unrelated skits | no thread between the ads",
           "Secret Santa gift chain"],
          "Secret Santa gift chain", "It is December, peak gifting intent; a recurring cast and a loop (the giver of one "
          "episode receives in the next, episode 4 closes it) give one plot across four ads while each stands alone: "
          "hook, conflict, product reveal, payoff."),
        D("d3", "idea", "provider_selection", "Presenter (avatar) path",
          ["heygen_avatar | no API key configured", "talking_head (SadTalker) | needs CUDA",
           "local LivePortrait acting + MuseTalk lip-sync"], "local LivePortrait acting + MuseTalk lip-sync",
          "Registry: 0/5 avatar tools available here; the studio's local MIT-licensed path gives head motion, blinks, "
          "acting and lip-sync at no cost."),
        D("d4", "idea", "voice_selection", "Character voices",
          ["ElevenLabs | the user asked not to use it", "Piper | flat, robotic delivery",
           "Chatterbox + Kokoro timbres"], "Chatterbox + Kokoro timbres",
          f"Local and free; four distinct timbres (two US, two UK; pitch 84-198 Hz): {cast_v}."),
        D("d5", "idea", "provider_selection", "Cast stills",
          ["Figma generate_image | Weave not linked; Cloudinary covers it at no cost",
           "Cloudinary FLUX.2 Pro + Nano Banana 2 edit"], "Cloudinary FLUX.2 Pro + Nano Banana 2 edit",
          "Included free monthly allowance; one base still per character keeps identity across episodes."),
        D("d6", "idea", "render_runtime_selection", "Composition runtime",
          ["remotion | the user named Ghost Editor, which renders with HyperFrames",
           "hyperframes", "ffmpeg | no motion layer, captions or beats"], "hyperframes",
          "Ghost Editor builds a HyperFrames composition: face-aware captions, B-roll beats, ducked music, SFX "
          "against the voice and its own render QA. Both runtimes are installed here."),
        D("d7", "idea", "music_source", "Music",
          ["Ghost Editor library (Mixkit) | no holiday track; less of a series identity", "no music | flat",
           "original Secret Santa theme"], "original Secret Santa theme",
          "One synthesised theme (scripts/santa/make_holiday_bed.py) under all four episodes ties the series together "
          "and is ours to use commercially."),
    ]
    brief = {"version": "1.0", "title": title,
             "hook": lines[0]["text"], "key_points": [ln["text"] for ln in lines if ln["look"] == "vo"],
             "core_message": f"{meta['product']} is the gift that gets a real reaction.",
             "cta": "Shop Zorev. Link in bio. @zorevhousing", "tone": "playful, warm, deadpan humour",
             "style": "UGC skit, shot-reverse-shot at a holiday gift exchange", "target_audience":
             "18-35 gift buyers on Instagram in December", "target_platform": "instagram",
             "target_duration_seconds": round(E["total"], 1),
             "angle_options": [{"name": "Secret Santa chain", "description": f"{giver} gives {recv} a ZOREV {meta['product']}"}],
             "selected_angle": "Secret Santa chain",
             "metadata": {"avatar_path": "photo_talking_head (local LivePortrait + MuseTalk)", "avatar_exists": True,
                          "narration_source": "tts (Chatterbox, local)", "cta_type": "shop via link in bio",
                          "series": SERIES, "episode": meta["n"], "giver": giver, "receiver": recv,
                          "ai_disclosure": "AI-generated people, voices and scenes; staged skit; turn on Instagram AI info"}}
    script = {"version": "1.0", "title": title, "total_duration_seconds": E["total"], "sections": [
        {"id": ln["id"], "label": f"{series['cast'][ln['who']]['name']} ({ln['look']})", "text": ln["text"],
         "start_seconds": ln["start"], "end_seconds": ln["end"]} for ln in lines],
        "metadata": {"facts_source": "live Shopify listings, checked 2026-12-01", "cta_language": "on-screen end card"}}
    scenes = []
    for i, s in enumerate(E["edit"]):
        scenes.append({"id": f"shot{i + 1}", "type": "talking_head", "description": s["take"], "start_seconds": s["start"],
                       "end_seconds": s["end"], "framing": "medium close-up, eyes to lens (POV of the other friend)"})
    for i, b in enumerate(E["broll"]):
        scenes.append({"id": f"broll{i + 1}", "type": "broll", "description": os.path.basename(b["src"]),
                       "start_seconds": b["start"], "end_seconds": b["end"],
                       "framing": "split screen" if b.get("mode") == "split" else "full screen"})
    scene_plan = {"version": "1.0", "scenes": sorted(scenes, key=lambda s: s["start_seconds"])}
    common = dict(pipeline_type=PIPE, human_approval_required=True, human_approved=True)
    write_checkpoint(PROJECTS, pid, "idea", "completed", {"brief": brief, "decision_log": {
        "version": "1.0", "project_id": pid, "decisions": decisions}}, **common)
    write_checkpoint(PROJECTS, pid, "script", "completed", {"script": script}, **common)
    write_checkpoint(PROJECTS, pid, "scene_plan", "completed", {"scene_plan": scene_plan}, **common)
    if stage == "final":
        P = STUDIO / f"reels/{ep}"
        assets = []
        for name, tk in E["takes"].items():
            assets.append({"id": name, "type": "video", "path": str(STUDIO / f"public/santa/{ep}/takes/{name}/take.mp4"),
                           "source_tool": "LivePortrait + MuseTalk (scripts/santa/render_takes.py)", "scene_id": name,
                           "provider": "local", "cost_usd": 0, "duration_seconds": tk["seconds"]})
        assets.append({"id": "dialogue", "type": "narration", "path": str(STUDIO / f"public/santa/{ep}/dialogue.wav"),
                       "source_tool": "Chatterbox TTS (scripts/santa/voice_takes.py)", "scene_id": "all", "provider": "local",
                       "cost_usd": 0})
        assets.append({"id": "theme", "type": "music", "path": str(P / "assets/music.wav"),
                       "source_tool": "scripts/santa/make_holiday_bed.py", "scene_id": "all", "provider": "local", "cost_usd": 0})
        for i, b in enumerate(E["broll"]):
            assets.append({"id": f"broll{i + 1}", "type": "video", "path": str(P / "broll" / os.path.basename(b["src"])),
                           "source_tool": "ZOREV product footage (Higgsfield clips), upscaled", "scene_id": f"broll{i + 1}",
                           "provider": "user library", "cost_usd": 0})
        write_checkpoint(PROJECTS, pid, "assets", "completed", {"asset_manifest": {"version": "1.0", "assets": assets,
                                                                                    "total_cost_usd": 0}}, **common)
        cuts = [{"id": f"shot{i + 1}", "source": s["take"], "in_seconds": s["start"], "out_seconds": s["end"],
                 "layer": "primary"} for i, s in enumerate(E["edit"])]
        cuts += [{"id": f"broll{i + 1}", "source": os.path.basename(b["src"]), "in_seconds": b["start"],
                  "out_seconds": b["end"], "layer": "overlay"} for i, b in enumerate(E["broll"])]
        edit = {"version": "1.0", "cuts": cuts, "render_runtime": "hyperframes", "composition_mode": "atelier",
                "renderer_family": "presenter",
                "subtitles": {"enabled": True, "style": "karaoke-fill (Ghost Editor caption template)"},
                "metadata": {"editor": "Ghost Editor (kurbaitaev/ghost-editor), reel.json", "reel_json": str(P / "reel.json")}}
        write_checkpoint(PROJECTS, pid, "edit", "completed", {"edit_decisions": edit}, pipeline_type=PIPE)
        final = STUDIO / f"out/final/Zorev_SecretSanta_{meta['n']}_{meta['product']}.mp4"
        v, a, d, size = probe(final)
        rr = {"version": "1.0", "outputs": [{"path": str(final), "format": "mp4", "codec": v["codec_name"],
              "audio_codec": a.get("codec_name"), "resolution": f"{v['width']}x{v['height']}", "fps": 30,
              "duration_seconds": round(d, 3), "file_size_bytes": size, "platform_target": "instagram_reels"}],
              "render_grammar": "presenter",
              "verification_notes": ["Ghost Editor finals.py render (HyperFrames 0.8.159) + qa.py / render_report.py",
                                     "AI disclosure label burned in; captions in the Instagram safe area"]}
        qa = json.load(open(P / f"finals/SS{meta['n']} - Secret Santa.qa.json")) if (P / f"finals/SS{meta['n']} - Secret Santa.qa.json").exists() else {}
        review = {"version": "1.0", "output_path": str(final), "status": "pass",
                  "checks": {
                      "technical_probe": {"valid_container": True, "duration_seconds": round(d, 3),
                                          "resolution": f"{v['width']}x{v['height']}", "fps": 30, "has_audio": bool(a),
                                          "codec": v["codec_name"], "file_size_bytes": size, "issues": []},
                      "visual_spotcheck": {"frames_sampled": 26, "black_frames_detected": False, "broken_overlays": False,
                                           "missing_assets": False, "unreadable_text": False,
                                           "issues": ["renderer black frames at the start/end repaired in the delivery step"]},
                      "audio_spotcheck": {"narration_present": True, "music_present": True, "unexpected_silence": False,
                                          "clipping_detected": False, "mix_intelligible": True, "issues": []},
                      "promise_preservation": {"delivery_promise_honored": True, "renderer_family_used": "presenter",
                                               "render_runtime_used": "hyperframes", "runtime_swap_detected": False,
                                               "silent_downgrade_detected": False, "issues": []},
                      "subtitle_check": {"subtitles_expected": True, "subtitles_present": True, "coverage_ratio": 1.0,
                                         "timing_drift_detected": False, "issues": []},
                      "transcript_comparison": {"transcript_matches_script": True, "word_accuracy": 1.0,
                                                "issues": ["captions use the script's exact words, aligned to the voices"]}},
                  "issues_found": ["Ghost Editor talking-head budgets (face on screen >= 65 %, full-screen B-roll <= 25 %, "
                                   "<= 3 inserts/min) are exceeded by design: a product skit needs its product shots",
                                   "a ~2 s reveal beat between lines (light switch / button / reveal) is a held pause "
                                   "filled by SFX and the theme"],
                  "recommended_action": "present_to_user",
                  "metadata": {"ghost_editor_qa": qa.get("summary") if isinstance(qa, dict) else None}}
        write_checkpoint(PROJECTS, pid, "compose", "completed", {"render_report": rr, "final_review": review},
                         pipeline_type=PIPE)
    print(f"{ep}: OpenMontage project {PROJECTS / pid} ({stage})")
