"use client";
// Login page showcase: a small 3D house that turns slowly (drag to turn it yourself).
import { useEffect, useState } from "react";

export default function LoginShowcase() {
  const [ready, setReady] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [still, setStill] = useState(false); // people who prefer less motion: no turning

  useEffect(() => {
    setStill(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    import("@google/model-viewer").then(() => setReady(true));
  }, []);

  return (
    <div className={`showcase${loaded ? " loaded" : ""}`}>
      <div className="showcase-glow" aria-hidden="true" />
      <div className="showcase-ring" aria-hidden="true" />
      <div className="showcase-model">
      {ready && (
        <model-viewer
          src="/demo-house.glb"
          alt="A small house in 3D"
          camera-controls="true"
          disable-zoom="true"
          disable-pan="true"
          interaction-prompt="none"
          {...(still ? {} : { "auto-rotate": "true" })}
          auto-rotate-delay="0"
          rotation-per-second="14deg"
          camera-orbit="25deg 72deg auto"
          field-of-view="24deg"
          shadow-intensity="0.8"
          shadow-softness="0.9"
          exposure="1.1"
          environment-image="neutral"
          ref={(el) => {
            if (el && !el.dataset.hooked) {
              el.dataset.hooked = "1";
              el.addEventListener("load", () => setLoaded(true));
              if (el.loaded) setLoaded(true);
            }
          }}
          style={{ width: "100%", height: "100%", background: "transparent", "--poster-color": "transparent" }}
        />
      )}
      </div>
      {!loaded && <span className="spinner showcase-spinner" aria-hidden="true" />}
      <div className="showcase-tag">Drag to turn</div>
    </div>
  );
}
