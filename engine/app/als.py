from __future__ import annotations

import gzip
import hashlib
from dataclasses import dataclass
from io import BufferedReader
from typing import Any, BinaryIO

from xml.etree import ElementTree as ET


def _strip_ns(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


@dataclass
class AlsParseResult:
    file_sha256: str
    song_graph: dict[str, Any]
    summary_text: str


def _hash_fileobj(fileobj: BinaryIO) -> str:
    h = hashlib.sha256()
    fileobj.seek(0)
    while True:
        chunk = fileobj.read(1024 * 1024)
        if not chunk:
            break
        h.update(chunk)
    fileobj.seek(0)
    return h.hexdigest()


def parse_als(fileobj: BinaryIO, *, max_tracks: int = 128, max_devices_per_track: int = 64) -> AlsParseResult:
    """Parse an Ableton `.als` (gzip-compressed XML) into a small, stable graph.

    This is intentionally heuristic: Ableton's XML schema is not publicly stable.
    We focus on extracting a useful subset for RAG + analysis.
    """

    sha = _hash_fileobj(fileobj)

    # Ableton `.als` files are gzip-compressed XML in most modern versions.
    gz = gzip.GzipFile(fileobj=BufferedReader(fileobj))

    live: dict[str, Any] = {
        "tempo": None,
        "time_signature": None,
        "set_name": None,
    }
    tracks: list[dict[str, Any]] = []

    current_track: dict[str, Any] | None = None
    in_tracks_section = False
    pending_set_name: str | None = None

    def commit_track() -> None:
        nonlocal current_track
        if current_track is None:
            return
        if len(tracks) < max_tracks:
            tracks.append(current_track)
        current_track = None

    # Streaming parse to avoid loading the full XML in memory.
    # NOTE: iterparse can still be heavy on very large sets; keep extraction minimal.
    for event, elem in ET.iterparse(gz, events=("start", "end")):
        tag = _strip_ns(elem.tag)

        if event == "start":
            if tag == "Tracks":
                in_tracks_section = True

            # Track types tend to be represented with these element names.
            if tag in {"MidiTrack", "AudioTrack", "ReturnTrack", "GroupTrack", "MasterTrack"}:
                # Close any previously-open track on malformed input.
                commit_track()
                current_track = {
                    "type": tag.replace("Track", "").lower(),
                    "name": None,
                    "devices": [],
                    "clips": {"midi": 0, "audio": 0},
                }

            # Heuristic: devices are often elements that end with 'Device'.
            if current_track is not None and tag.endswith("Device") and tag not in {"DeviceChain"}:
                if len(current_track["devices"]) < max_devices_per_track:
                    current_track["devices"].append({"tag": tag, "name": None})

        else:  # event == 'end'
            # Extract tempo-ish values if present.
            if live["tempo"] is None and tag.lower() in {"tempo", "mastertempo"}:
                v = elem.attrib.get("Value")
                if v is not None:
                    try:
                        live["tempo"] = float(v)
                    except ValueError:
                        pass

            # Extract time signature-ish values if present.
            if live["time_signature"] is None and "timesignature" in tag.lower():
                num = elem.attrib.get("Numerator") or elem.attrib.get("NumeratorValue")
                den = elem.attrib.get("Denominator") or elem.attrib.get("DenominatorValue")
                if num and den:
                    live["time_signature"] = f"{num}/{den}"

            # Extract a set name (best-effort). Ableton often stores names in nested "Name" nodes.
            if live["set_name"] is None and tag in {"Name", "EffectiveName", "UserName"}:
                v = elem.attrib.get("Value")
                if v:
                    # Capture the very first name encountered outside tracks as a candidate set name.
                    if not in_tracks_section and not pending_set_name:
                        pending_set_name = str(v)
                    # Capture track names if we're inside a track.
                    if current_track is not None and not current_track.get("name"):
                        current_track["name"] = str(v)
                    # Capture device names (best-effort): set on the most recent device.
                    if current_track is not None and current_track.get("devices"):
                        last = current_track["devices"][-1]
                        if last.get("name") is None and last.get("tag") != "DeviceChain":
                            last["name"] = str(v)

            # Clip counting (very heuristic)
            if current_track is not None and tag in {"MidiClip", "AudioClip"}:
                if tag == "MidiClip":
                    current_track["clips"]["midi"] += 1
                else:
                    current_track["clips"]["audio"] += 1

            if tag in {"MidiTrack", "AudioTrack", "ReturnTrack", "GroupTrack", "MasterTrack"}:
                commit_track()

            if tag == "Tracks":
                in_tracks_section = False

            # Free memory aggressively.
            elem.clear()

    if live["set_name"] is None and pending_set_name:
        live["set_name"] = pending_set_name

    song_graph = {
        "live": live,
        "tracks": tracks,
    }

    # Compact text for embeddings/RAG.
    lines: list[str] = []
    if live.get("set_name"):
        lines.append(f"Set: {live['set_name']}")
    if live.get("tempo") is not None:
        lines.append(f"Tempo: {live['tempo']}")
    if live.get("time_signature"):
        lines.append(f"TimeSignature: {live['time_signature']}")
    lines.append(f"Tracks: {len(tracks)}")
    for i, t in enumerate(tracks[:24]):
        name = t.get("name") or f"Track {i+1}"
        ttype = t.get("type")
        devices = t.get("devices") or []
        device_names = [d.get("name") or d.get("tag") for d in devices[:8]]
        clips = t.get("clips") or {}
        lines.append(
            f"- {i}: {name} ({ttype}) devices={', '.join(device_names) if device_names else 'none'} clips_midi={clips.get('midi', 0)} clips_audio={clips.get('audio', 0)}"
        )

    summary = "\n".join(lines).strip()
    return AlsParseResult(file_sha256=sha, song_graph=song_graph, summary_text=summary)

