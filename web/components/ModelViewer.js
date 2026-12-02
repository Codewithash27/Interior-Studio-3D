"use client";
// 3D viewer for a GLB file with view controls:
//   view: 3D / Top / Drawing (the uploaded plan), and switches for Colours and Furniture.
import { useEffect, useRef, useState } from "react";
import { apiBlob } from "@/lib/api";

const ORBIT = { "3d": "35deg 62deg auto", top: "0deg 0.01deg auto" };
// grey model when colours are off (like a clay/solid view): neutral grey, matte, no shine,
// with the more directional "legacy" light so the shapes stay clear
const GREY = [0.3, 0.3, 0.3];
const GREY_GLASS = [0.45, 0.45, 0.45];
// material names from the build: room_* (walls, floor, doors, windows) and furn_* (furniture)
const isRoom = (name) => /^(room_|wall_)/.test(name || "");
const isGlass = (name) => /glass|bcd3dd|dfe9ec/.test(name || "");

export default function ModelViewer({ file, drawing }) {
  const viewer = useRef(null);
  const originals = useRef([]); // each material with its own colour
  const [ready, setReady] = useState(false);
  const [src, setSrc] = useState(null);
  const [state, setState] = useState("loading"); // loading | ready | error
  const [view, setView] = useState("3d");
  const [colours, setColours] = useState(true);
  const [furniture, setFurniture] = useState(true);
  const [plan, setPlan] = useState(null); // drawing picture

  useEffect(() => {
    import("@google/model-viewer").then(() => setReady(true));
  }, []);

  // fetch the model with the login token
  useEffect(() => {
    let url = null;
    let cancelled = false;
    setState("loading");
    apiBlob(`/files/${file.id}`)
      .then((blob) => {
        if (cancelled) return;
        url = URL.createObjectURL(new Blob([blob], { type: "model/gltf-binary" }));
        setSrc(url);
      })
      .catch(() => !cancelled && setState("error"));
    return () => {
      cancelled = true;
      if (url) setTimeout(() => URL.revokeObjectURL(url), 5000);
    };
  }, [file]);

  // the drawing picture, only when that view is chosen
  useEffect(() => {
    if (view !== "drawing" || plan || !drawing) return;
    let url = null;
    apiBlob(`/files/${drawing.id}/preview`)
      .then((blob) => setPlan((url = URL.createObjectURL(blob))))
      .catch(() => setPlan("error"));
    return () => url && setTimeout(() => URL.revokeObjectURL(url), 5000);
  }, [view, plan, drawing]);

  // load / error events; remember each material's colour once loaded
  useEffect(() => {
    const el = viewer.current;
    if (!el) return;
    const onLoad = () => {
      originals.current = (el.model?.materials || []).map((m) => ({
        m,
        colour: [...m.pbrMetallicRoughness.baseColorFactor],
        metal: m.pbrMetallicRoughness.metallicFactor,
        rough: m.pbrMetallicRoughness.roughnessFactor,
        room: isRoom(m.name),
        glass: isGlass(m.name),
        texture: m.pbrMetallicRoughness.baseColorTexture?.texture || null, // wood grain, fabric, tiles
      }));
      setState("ready");
    };
    const onError = () => setState("error");
    el.addEventListener("load", onLoad);
    el.addEventListener("error", onError);
    if (el.loaded) onLoad();
    return () => {
      el.removeEventListener("load", onLoad);
      el.removeEventListener("error", onError);
    };
  }, [ready, src]);

  // colours on/off and furniture shown/hidden
  useEffect(() => {
    if (state !== "ready") return;
    for (const { m, colour, metal, rough, room, glass, texture } of originals.current) {
      const rgb = colours ? colour.slice(0, 3) : glass ? GREY_GLASS : GREY;
      const hidden = !furniture && !room;
      const pbr = m.pbrMetallicRoughness;
      pbr.setBaseColorFactor([...rgb, hidden ? 0 : colour[3]]);
      pbr.setMetallicFactor(colours ? metal : 0); // grey model: matte, no shine
      pbr.setRoughnessFactor(colours ? rough : 0.85);
      if (texture) pbr.baseColorTexture.setTexture(colours ? texture : null); // grey model: plain clay
      m.setAlphaMode(hidden ? "BLEND" : "OPAQUE");
    }
  }, [colours, furniture, state]);

  // camera for 3D / top view (model-viewer moves there smoothly)
  useEffect(() => {
    const el = viewer.current;
    if (el && state === "ready" && ORBIT[view]) {
      el.cameraOrbit = ORBIT[view];
      el.fieldOfView = "auto";
    }
  }, [view, state]);

  const showModel = view !== "drawing";

  // full screen: the browser's own full screen where possible, else the viewer fills the window
  const box = useRef(null);
  const [full, setFull] = useState(false);
  function toggleFull() {
    if (full) {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      setFull(false);
    } else {
      box.current?.requestFullscreen?.().catch(() => {});
      setFull(true);
    }
  }
  useEffect(() => {
    if (!full) return;
    const onChange = () => !document.fullscreenElement && setFull(false);
    const onKey = (e) => e.key === "Escape" && setFull(false);
    document.addEventListener("fullscreenchange", onChange);
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("fullscreenchange", onChange);
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [full]);

  return (
    <div className={`viewer${full ? " viewer-full" : ""}`} ref={box}>
      <div className="viewer-bar">
        <div className="segmented" role="radiogroup" aria-label="View">
          {[
            ["3d", "3D view"],
            ["top", "Top view"],
            ["drawing", "Drawing"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="radio"
              aria-checked={view === key}
              className={view === key ? "on" : ""}
              disabled={key === "drawing" && !drawing}
              onClick={() => setView(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="toggles">
          <Toggle label="Colours" checked={colours} disabled={!showModel || state !== "ready"} onChange={setColours} />
          <Toggle label="Furniture" checked={furniture} disabled={!showModel || state !== "ready"} onChange={setFurniture} />
          <button type="button" className="viewer-full-btn" onClick={toggleFull} aria-pressed={full}
            title={full ? "Exit full screen (Esc)" : "Full screen"} aria-label={full ? "Exit full screen" : "Full screen"}>
            <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
              <path d={full ? "M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5" : "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"}
                fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </div>
      </div>

      <div className="viewer-box">
        {ready && src && state !== "error" && (
          <model-viewer
            ref={viewer}
            src={src}
            alt="3D view of the room"
            camera-controls="true"
            touch-action="pan-y"
            shadow-intensity={furniture ? "0.7" : "0"}
            exposure="1.05"
            environment-image={colours ? "neutral" : "legacy"}
            camera-orbit={ORBIT["3d"]}
            interpolation-decay="120"
            interaction-prompt="none"
            style={{ width: "100%", height: "100%", background: "transparent", display: showModel ? "block" : "none" }}
          />
        )}
        {view === "drawing" && (
          <div className="viewer-plan">
            {plan && plan !== "error" && <img src={plan} alt="Your drawing" />}
            {!plan && <div className="viewer-note">Loading the drawing…</div>}
            {plan === "error" && <div className="viewer-note">The drawing could not be shown.</div>}
          </div>
        )}
        {showModel && state === "loading" && <div className="viewer-note"><span className="spinner" />Loading 3D view…</div>}
        {state === "error" && <div className="viewer-note">The 3D view could not be shown. You can still download the files below.</div>}
        {showModel && state === "ready" && (
          <div className="viewer-hint">{view === "top" ? "Seen from above · scroll to zoom" : "Drag to turn · scroll or pinch to zoom"}</div>
        )}
      </div>
    </div>
  );
}

function Toggle({ label, checked, disabled, onChange }) {
  return (
    <label className={`switch${disabled ? " disabled" : ""}`}>
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      <span className="track" aria-hidden="true"><span className="knob" /></span>
      {label}
    </label>
  );
}
