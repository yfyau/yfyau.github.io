import React from "react";
import ReactDOM from "react-dom";
import { act } from "react-dom/test-utils";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import PortfolioV2 from "./PortfolioV2";

const Still = "/v2/mascot/bee-coding-still.webp";
const StillAlt = "A matte 3D bee coding at a laptop";

let env;

// A GL context that links, draws and reads back an opaque pixel unless a test says otherwise.
const createGl = () => {
  const gl = {
    NO_ERROR: 0,
    LINK_STATUS: "link",
    linked: true,
    error: 0,
    alpha: 255,
    lost: false,
    draws: 0,
    reads: 0,
    loseContext: vi.fn(),
    isContextLost: () => gl.lost,
    getError: () => gl.error,
    getProgramParameter: () => gl.linked,
    getProgramInfoLog: () => "varyings do not match",
    getShaderInfoLog: () => "",
    getAttribLocation: () => 0,
    getExtension: (name) => name === "WEBGL_lose_context" ? { loseContext: gl.loseContext } : null,
    drawArrays: () => { gl.draws += 1; },
    readPixels: (x, y, w, h, format, type, pixel) => { gl.reads += 1; pixel[3] = gl.alpha; },
  };
  ["createProgram", "createShader", "shaderSource", "compileShader", "attachShader", "linkProgram", "useProgram",
    "bindBuffer", "createBuffer", "bufferData", "enableVertexAttribArray", "vertexAttribPointer", "bindTexture",
    "createTexture", "texParameteri", "texImage2D"].forEach((name) => { gl[name] = vi.fn(() => ({})); });
  return gl;
};

beforeEach(() => {
  const media = Object.assign(new EventTarget(), { matches: false });
  env = { media, observers: [], gl: createGl(), frames: new Map(), nextFrame: 1, hidden: false, paused: true, readyState: 4 };
  vi.stubGlobal("matchMedia", () => media);
  vi.stubGlobal("IntersectionObserver", class {
    constructor(callback) {
      Object.assign(this, { callback, targets: [], connected: true });
      env.observers.push(this);
    }
    observe(target) { this.targets.push(target); }
    disconnect() { this.connected = false; }
  });
  vi.useFakeTimers({ toFake: ["requestAnimationFrame", "cancelAnimationFrame", "setTimeout", "clearTimeout"] });
  env.warn = vi.spyOn(console, "warn").mockImplementation(() => {});
  vi.spyOn(document, "hidden", "get").mockImplementation(() => env.hidden);
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation((type) => type === "webgl" ? env.gl : null);
  vi.spyOn(HTMLMediaElement.prototype, "readyState", "get").mockImplementation(() => env.readyState);
  env.play = vi.spyOn(HTMLMediaElement.prototype, "play").mockImplementation(function () {
    env.mutedAtPlay = this.muted && this.defaultMuted;
    env.paused = false;
    return Promise.resolve();
  });
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => { env.paused = true; });
  env.load = vi.spyOn(HTMLMediaElement.prototype, "load").mockImplementation(() => {});
  HTMLVideoElement.prototype.requestVideoFrameCallback = (callback) => {
    env.frames.set(env.nextFrame, callback);
    return env.nextFrame++;
  };
  HTMLVideoElement.prototype.cancelVideoFrameCallback = (id) => { env.frames.delete(id); };

  const container = document.createElement("div");
  document.body.appendChild(container);
  act(() => { ReactDOM.render(<PortfolioV2 />, container); });
  env.container = container;
  env.art = container.querySelector(".v2-hero-art");
});

afterEach(() => {
  ReactDOM.unmountComponentAtNode(env.container);
  env.container.remove();
  delete HTMLVideoElement.prototype.requestVideoFrameCallback;
  delete HTMLVideoElement.prototype.cancelVideoFrameCallback;
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const still = () => env.art.querySelector(".v2-hero-still");
const canvas = () => env.art.querySelector("canvas");
const video = () => env.art.querySelector("video");
const shown = () => env.art.dataset.loopVisible === "true";
const fire = (target, type) => act(() => { target.dispatchEvent(new Event(type)); });
const intersect = (target, isIntersecting) => act(() => {
  env.observers.filter((observer) => observer.connected && observer.targets.includes(target))
    .forEach((observer) => observer.callback([{ target, isIntersecting }]));
});
const paint = () => act(() => { vi.advanceTimersByTime(34); });
// Runs the pending frame outside act(), which would batch the update a browser commits at once.
const videoFrame = () => {
  const callbacks = [...env.frames.values()];
  env.frames.clear();
  callbacks.forEach((callback) => callback(0, {}));
};
const setReduced = (matches) => act(() => {
  env.media.matches = matches;
  env.media.dispatchEvent(new Event("change"));
});
const setHidden = (hidden) => {
  env.hidden = hidden;
  fire(document, "visibilitychange");
};
const request = () => {
  fire(still(), "load");
  intersect(still(), true);
  paint();
};
const start = () => {
  request();
  intersect(canvas(), true);
};
const warnings = () => env.warn.mock.calls.map(([text]) => text);
const expectOneWarning = (reason) => {
  expect(warnings()).toHaveLength(1);
  expect(warnings()[0]).toContain(reason);
};
const expectStill = () => {
  expect(shown()).toBe(false);
  expect(env.art.children).toHaveLength(1);
  expect(still().getAttribute("src")).toBe(Still);
  expect(still().getAttribute("alt")).toBe(StillAlt);
  expect(env.container.innerHTML).not.toContain("bee-coding-loop");
};

it("requests the loop only after the still settles, on screen and after a paint", () => {
  expectStill();
  intersect(still(), true);
  paint();
  expectStill();
  fire(still(), "load");
  paint();
  expectStill();
  intersect(still(), true);
  expectStill();
  intersect(still(), false);
  paint();
  expectStill();
  intersect(still(), true);
  paint();

  expect(video().getAttribute("src")).toBe("/v2/mascot/bee-coding-loop.mp4");
  expect(video().loop).toBe(true);
  expect(video().hasAttribute("playsinline")).toBe(true);
  expect(video().getAttribute("aria-hidden")).toBe("true");
  expect(video().getAttribute("tabindex")).toBe("-1");
  expect(canvas().getAttribute("aria-hidden")).toBe("true");
  expect(env.play).not.toHaveBeenCalled();
  intersect(canvas(), true);
  expect(env.play).toHaveBeenCalledTimes(1);
  expect(env.mutedAtPlay).toBe(true);
});

it("swaps in the same callback that draws the first real frame", () => {
  start();
  fire(video(), "playing");
  expect(shown()).toBe(false);

  // An empty upload reports no error, so the still stays until the bee is really there.
  env.gl.alpha = 0;
  videoFrame();
  expect(env.gl.draws).toBe(1);
  expect(shown()).toBe(false);

  env.gl.alpha = 255;
  videoFrame();
  expect(env.gl.draws).toBe(2);
  expect(shown()).toBe(true);
  expect(still().getAttribute("alt")).toBe(StillAlt);
  videoFrame();
  expect(env.gl.draws).toBe(3);
  act(() => { vi.advanceTimersByTime(60000); });
  expect(env.warn).not.toHaveBeenCalled();
});

it("keeps the still and downloads nothing without working WebGL", () => {
  const sources = vi.spyOn(HTMLMediaElement.prototype, "src", "set");
  env.gl.linked = false;
  request();
  expectStill();
  expect(sources).not.toHaveBeenCalled();
  expect(env.play).not.toHaveBeenCalled();
  expectOneWarning("shader or link failure: varyings do not match");
});

it("keeps the still and downloads nothing when there is no WebGL context", () => {
  const sources = vi.spyOn(HTMLMediaElement.prototype, "src", "set");
  env.gl = null;
  request();
  expectStill();
  expect(sources).not.toHaveBeenCalled();
  expectOneWarning("no WebGL");
});

it.each([
  ["a GL error on the first frame", "WebGL error 1282", () => { env.gl.error = 1282; videoFrame(); }],
  ["a context lost before the first frame", "WebGL context lost", () => { env.gl.lost = true; videoFrame(); }],
  ["a lost context", "WebGL context lost", () => { videoFrame(); expect(shown()).toBe(true); fire(canvas(), "webglcontextlost"); }],
  ["a video error", "video error 3", () => { videoFrame(); expect(shown()).toBe(true); fire(video(), "error"); }],
  ["a video error before the first frame", "video error 3", () => { fire(video(), "error"); }],
  ["two failures at once", "WebGL context lost", () => act(() => {
    const source = video();
    canvas().dispatchEvent(new Event("webglcontextlost"));
    source.dispatchEvent(new Event("error"));
  })],
])("returns to the still after %s, and does not try again", (_name, reason, breakIt) => {
  start();
  Object.defineProperty(video(), "error", { value: { code: 3, message: "decode" } });
  breakIt();
  expectStill();
  expect(env.frames.size).toBe(0);
  expect(env.paused).toBe(true);
  setReduced(true);
  setReduced(false);
  paint();
  expectStill();
  act(() => { vi.advanceTimersByTime(60000); });
  expectOneWarning(reason);
});

it.each([
  ["a GL error", "WebGL error 1285", () => { env.gl.error = 1285; }],
  ["an empty upload", "empty picture", () => { env.gl.alpha = 0; }],
])("returns to the still after %s later in playback", (_name, reason, breakIt) => {
  start();
  videoFrame();
  expect(shown()).toBe(true);
  breakIt();
  // One second of video.
  for (let i = 0; i < 25; i += 1) videoFrame();
  expectStill();
  expectOneWarning(reason);
  expect(env.frames.size).toBe(0);
  expect(env.paused).toBe(true);
});

it.each([
  ["a GL error", "WebGL error 1285", () => { env.gl.error = 1285; }],
  ["an empty upload", "empty picture", () => { env.gl.alpha = 0; }],
])("returns to the still when the first frame after a resume has %s", (_name, reason, breakIt) => {
  start();
  videoFrame();
  videoFrame();
  intersect(canvas(), false);
  breakIt();
  intersect(canvas(), true);
  expect(shown()).toBe(true);
  videoFrame();
  expectStill();
  expectOneWarning(reason);
  expect(env.frames.size).toBe(0);
});

it("does not read the canvas back on every frame", () => {
  start();
  for (let i = 0; i < 100; i += 1) videoFrame();
  expect(shown()).toBe(true);
  expect(env.gl.draws).toBe(100);
  expect(env.gl.reads).toBe(4);
});

// Leaves every play() pending, to be rejected by the test in order.
const holdPlay = () => {
  const rejections = [];
  env.play.mockImplementation(() => new Promise((_resolve, reject) => { rejections.push(reject); }));
  return (name) => act(async () => { rejections.shift()(new DOMException("play() rejected", name)); });
};

it("returns to the still when play() is refused, but not when a pause interrupts it", async () => {
  const settle = holdPlay();
  start();
  intersect(canvas(), false);
  await settle("AbortError");
  expect(video()).not.toBeNull();
  intersect(canvas(), true);
  videoFrame();
  expect(shown()).toBe(true);
  expect(env.warn).not.toHaveBeenCalled();
  await settle("NotAllowedError");
  expectStill();
  expectOneWarning("play() rejected: NotAllowedError");
});

it("ignores a paused attempt that is rejected after playback has resumed", async () => {
  const settle = holdPlay();
  start();
  videoFrame();
  intersect(canvas(), false);
  intersect(canvas(), true);
  await settle("AbortError");
  expect(env.play).toHaveBeenCalledTimes(2);
  expect(shown()).toBe(true);
  expect(env.warn).not.toHaveBeenCalled();
});

it("retries once when play() is interrupted without a pause, then returns to the still", async () => {
  const settle = holdPlay();
  start();
  videoFrame();
  expect(shown()).toBe(true);
  await settle("AbortError");
  expect(env.play).toHaveBeenCalledTimes(2);
  expect(shown()).toBe(true);
  expect(env.warn).not.toHaveBeenCalled();
  await settle("AbortError");
  expect(env.play).toHaveBeenCalledTimes(2);
  expectStill();
  expectOneWarning("play() rejected: AbortError");
});

it.each([
  ["no frame can be drawn", "no video frame", () => { env.readyState = 1; }],
  ["the picture stays empty", "empty picture", () => { env.gl.alpha = 0; }],
])("warns once, and keeps waiting, when %s for ten visible seconds", (_name, reason, breakIt) => {
  const wait = (seconds) => act(() => {
    for (let i = 0; i < seconds; i += 1) {
      videoFrame();
      vi.advanceTimersByTime(1000);
    }
  });
  breakIt();
  start();
  wait(9);
  intersect(canvas(), false);
  wait(60);
  intersect(canvas(), true);
  wait(9);
  expect(env.warn).not.toHaveBeenCalled();
  wait(30);
  expectOneWarning(reason);
  expect(shown()).toBe(false);

  env.readyState = 4;
  env.gl.alpha = 255;
  videoFrame();
  expect(shown()).toBe(true);
  expect(warnings()).toHaveLength(1);
});

it("pauses the video and the drawing off screen and in a hidden tab", () => {
  start();
  videoFrame();
  const expectRunning = (running) => {
    expect(env.paused).toBe(!running);
    expect(env.frames.size).toBe(running ? 1 : 0);
    expect(shown()).toBe(true);
  };
  expectRunning(true);
  intersect(canvas(), false);
  expectRunning(false);
  setHidden(true);
  intersect(canvas(), true);
  expectRunning(false);
  setHidden(false);
  expectRunning(true);
  setHidden(true);
  expectRunning(false);
  setHidden(false);
  expectRunning(true);
  expect(env.play).toHaveBeenCalledTimes(3);
  expect(env.warn).not.toHaveBeenCalled();
});

it("never requests the loop with reduced motion and follows a live preference change", () => {
  setReduced(true);
  request();
  expectStill();
  expect(env.play).not.toHaveBeenCalled();

  setReduced(false);
  intersect(still(), true);
  paint();
  intersect(canvas(), true);
  videoFrame();
  expect(shown()).toBe(true);
  const removed = video();
  setReduced(true);
  expectStill();
  expect(env.paused).toBe(true);
  expect(removed.hasAttribute("src")).toBe(false);

  setReduced(false);
  expect(shown()).toBe(false);
  intersect(canvas(), true);
  videoFrame();
  expect(shown()).toBe(true);
});

it("releases the video, the context and its listeners on unmount", () => {
  start();
  videoFrame();
  const source = video();
  const surface = canvas();
  const errors = vi.spyOn(console, "error").mockImplementation(() => {});
  ReactDOM.unmountComponentAtNode(env.container);
  expect(env.paused).toBe(true);
  expect(env.frames.size).toBe(0);
  expect(source.hasAttribute("src")).toBe(false);
  expect(env.load).toHaveBeenCalledTimes(1);
  expect(env.gl.loseContext).toHaveBeenCalledTimes(1);
  expect(env.observers.filter((observer) => observer.targets.includes(surface)).every((o) => !o.connected)).toBe(true);
  source.dispatchEvent(new Event("error"));
  surface.dispatchEvent(new Event("webglcontextlost"));
  setHidden(false);
  // The browser may deliver an intersection it had already queued.
  env.observers.filter((observer) => observer.targets.includes(surface))
    .forEach((observer) => observer.callback([{ target: surface, isIntersecting: true }]));
  vi.advanceTimersByTime(60000);
  expect(env.play).toHaveBeenCalledTimes(1);
  expect(env.frames.size).toBe(0);
  expect(env.paused).toBe(true);
  expect(errors).not.toHaveBeenCalled();
  expect(env.warn).not.toHaveBeenCalled();
});

it("draws from the page's own frames when the browser has no video frame callback", () => {
  delete HTMLVideoElement.prototype.requestVideoFrameCallback;
  start();
  expect(shown()).toBe(false);
  vi.advanceTimersByTime(17);
  expect(shown()).toBe(true);
  const { draws } = env.gl;
  vi.advanceTimersByTime(34);
  expect(env.gl.draws).toBeGreaterThan(draws);
  intersect(canvas(), false);
  const stopped = env.gl.draws;
  vi.advanceTimersByTime(100);
  expect(env.gl.draws).toBe(stopped);
});
