import React from "react";
const { useEffect, useRef } = React;

const Source = "/v2/mascot/bee-coding-loop.mp4";
const Size = 1088;
// Reading the canvas back is slow, so only one drawn frame in this many is checked: about one a second.
const CheckEvery = 25;
const WarnAfterMs = 10000;

const vertexShader = `
attribute vec2 p;
varying highp vec2 uv;
void main() {
  uv = vec2(p.x, 1.0 - p.y) * vec2(1.0, 0.5);
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

// The remap clears codec noise near 0 and makes near-solid fully solid, leaving the soft shadow alone.
const fragmentShader = `
precision highp float;
varying highp vec2 uv;
uniform sampler2D v;
void main() {
  float a = texture2D(v, uv + vec2(0.0, 0.5)).g * 255.0;
  a = min(a * smoothstep(0.5, 2.5, a) / 253.0, 1.0);
  gl_FragColor = vec4(texture2D(v, uv).rgb * a, a);
}`;

// Draws the packed video (colour on top, alpha below) on a transparent canvas, or returns what went wrong.
function createPainter(canvas) {
  const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false });
  if (!gl) return { problem: "no WebGL" };
  const program = gl.createProgram();
  const shaders = [[gl.VERTEX_SHADER, vertexShader], [gl.FRAGMENT_SHADER, fragmentShader]].map(([type, text]) => {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, text);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    return shader;
  });
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    const logs = [gl.getProgramInfoLog(program), ...shaders.map((shader) => gl.getShaderInfoLog(shader))];
    return { problem: `shader or link failure: ${logs.filter(Boolean).join(" ") || "no details"}` };
  }
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, "p");
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  // The canvas has one pixel per video pixel, so samples never cross the seam between colour and alpha.
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  return {
    draw(video) {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, video);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    },
    error() {
      if (gl.isContextLost()) return "WebGL context lost";
      const code = gl.getError();
      return code === gl.NO_ERROR ? null : `WebGL error ${code}`;
    },
    // The bee covers the centre in every frame. Some browsers upload an empty picture without an error.
    hasPicture() {
      const pixel = new Uint8Array(4);
      gl.readPixels(Size / 2, Size / 2, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      return pixel[3] > 127;
    },
    // Browsers keep only a few contexts, and each mount makes one.
    release: () => gl.getExtension("WEBGL_lose_context")?.loseContext(),
  };
}

// The still hides every failure from a visitor, so the console has to name it.
const warn = (text) => console.warn(`Hero animation: ${text}`);

// Reports "ready" in the frame that first draws the bee, or "failed" when the still must stay.
export default function HeroLoop({ onState }) {
  const canvasRef = useRef(null);
  const videoRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    const painter = createPainter(canvas);
    if (painter.problem) {
      warn(`${painter.problem}. Showing the still.`);
      onState("failed");
      return undefined;
    }

    let finished = false;
    let ready = false;
    let running = false;
    let untilCheck = 0;
    let attempt = 0;
    let warnTimer;
    let warned = false;
    let waitingFor = "no video frame";
    let onScreen = !window.IntersectionObserver;
    let frame;
    const byVideoFrame = typeof video.requestVideoFrameCallback === "function";
    const fail = (reason) => {
      if (finished) return;
      finished = true;
      warn(`${reason}. Showing the still.`);
      onState("failed");
    };
    const onContextLost = () => fail("WebGL context lost");
    const onVideoError = () => fail(`video error ${video.error?.code} ${video.error?.message || ""}`.trim());

    const requestDraw = () => {
      frame = byVideoFrame ? video.requestVideoFrameCallback(draw) : window.requestAnimationFrame(draw);
    };
    const draw = () => {
      if (video.readyState >= 2) {
        painter.draw(video);
        if (untilCheck > 0) {
          untilCheck -= 1;
        } else {
          const hasPicture = painter.hasPicture();
          // Before the swap an empty picture only means waiting; after it, the still has to come back.
          const problem = painter.error() || (ready && !hasPicture && "empty picture");
          if (problem) {
            fail(problem);
            return;
          }
          waitingFor = "empty picture";
          if (hasPicture) {
            untilCheck = CheckEvery - 1;
            if (!ready) {
              ready = true;
              // React 16 commits this at once, so the still leaves in the frame that shows the canvas.
              onState("ready");
            }
          }
        }
      }
      requestDraw();
    };
    const play = (canRetry) => {
      attempt += 1;
      const current = attempt;
      video.play()?.catch((error) => {
        // Pausing interrupts a pending play(), which the next update() starts again.
        if (current !== attempt) return;
        if (error.name === "AbortError" && canRetry) play(false);
        else fail(`play() rejected: ${error.name}`);
      });
    };
    const stop = () => {
      attempt += 1;
      window.clearTimeout(warnTimer);
      video.pause();
      if (byVideoFrame) video.cancelVideoFrameCallback(frame);
      else window.cancelAnimationFrame(frame);
    };
    const update = () => {
      // The browser may still deliver an intersection it queued before the cleanup.
      if (finished) return;
      const run = onScreen && !document.hidden;
      if (run === running) return;
      running = run;
      if (run) {
        // Check the first frame after every start.
        untilCheck = 0;
        requestDraw();
        play(true);
        warnTimer = window.setTimeout(() => {
          if (ready || warned) return;
          warned = true;
          warn(`${waitingFor} after ${WarnAfterMs / 1000} seconds (readyState ${video.readyState}, networkState ${video.networkState}, paused ${video.paused}). Still waiting.`);
        }, WarnAfterMs);
      } else {
        stop();
      }
    };

    canvas.addEventListener("webglcontextlost", onContextLost);
    video.addEventListener("error", onVideoError);
    document.addEventListener("visibilitychange", update);
    const observer = window.IntersectionObserver && new window.IntersectionObserver((entries) => {
      onScreen = entries[entries.length - 1].isIntersecting;
      update();
    });
    observer?.observe(canvas);

    // React 16 omits the muted attribute, which some browsers need to play without a tap.
    video.defaultMuted = true;
    video.muted = true;
    // Set here, not in the markup, so nothing downloads without WebGL.
    video.src = Source;
    update();

    return () => {
      finished = true;
      stop();
      observer?.disconnect();
      document.removeEventListener("visibilitychange", update);
      video.removeEventListener("error", onVideoError);
      canvas.removeEventListener("webglcontextlost", onContextLost);
      video.removeAttribute("src");
      video.load();
      painter.release();
    };
  }, [onState]);

  // No autoPlay: some browsers would then start and stop the video themselves.
  return (
    <>
      <canvas ref={canvasRef} className="v2-hero-loop" width={Size} height={Size} aria-hidden="true" />
      <video ref={videoRef} className="v2-hero-loop-source" loop playsInline preload="auto" aria-hidden="true" tabIndex={-1} />
    </>
  );
}
