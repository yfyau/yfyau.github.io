import React from "react";
import ReactDOM from "react-dom";
import ReactDOMServer from "react-dom/server";
import { act } from "react-dom/test-utils";
import { expect, it, vi } from "vitest";

import PortfolioV2 from "./PortfolioV2";

const renderV2 = () => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  act(() => {
    ReactDOM.render(<PortfolioV2 />, container);
  });
  return container;
};

// Renders with motion allowed, a controllable viewport and a stubbed video player.
const renderInterestVideo = ({ reduced = false, play = () => Promise.resolve() } = {}) => {
  const media = Object.assign(new EventTarget(), { matches: reduced });
  const observers = [];
  vi.stubGlobal("matchMedia", () => media);
  vi.stubGlobal("IntersectionObserver", class {
    constructor(callback, options) {
      Object.assign(this, { callback, options, targets: [], connected: true });
      observers.push(this);
    }
    observe(target) { this.targets.push(target); }
    unobserve() {}
    disconnect() { this.connected = false; }
  });
  const playSpy = vi.spyOn(HTMLMediaElement.prototype, "play").mockImplementation(play);
  const container = renderV2();
  const art = container.querySelector(".v2-interest-art");
  const observer = observers.find(({ targets }) => targets.includes(art));
  return {
    container,
    art,
    observer,
    playSpy,
    tabs: container.querySelectorAll(".v2-interest-tab"),
    still: () => art.querySelector('img:not([aria-hidden="true"])'),
    videos: () => Array.from(art.querySelectorAll("video")),
    select: (tab) => act(() => { tab.dispatchEvent(new MouseEvent("click", { bubbles: true })); }),
    fire: (target, type) => act(() => { target.dispatchEvent(new Event(type)); }),
    intersect: (isIntersecting) => act(() => { observer.callback([{ target: art, isIntersecting }]); }),
    setReduced: (matches) => act(() => {
      media.matches = matches;
      media.dispatchEvent(new Event("change"));
    }),
    restore: () => {
      playSpy.mockRestore();
      vi.unstubAllGlobals();
    },
  };
};

const cleanup = (container) => {
  ReactDOM.unmountComponentAtNode(container);
  document.body.removeChild(container);
};

it("renders the v2 playful structure and all five destinations", () => {
  const container = renderV2();

  expect(container.querySelector(".v2-site")).not.toBeNull();
  expect(container.querySelector("#v2-hero-title").textContent).toBe("Hi, I’m Jason Yau.");
  expect(container.querySelector(".v2-hero-lead").textContent.trim()).toBe("The person bugs keep finding.");
  const flyingBee = container.querySelector(".v2-hero-lead svg.v2-flying-bee");
  expect(flyingBee.getAttribute("aria-hidden")).toBe("true");
  expect(flyingBee.getAttribute("focusable")).toBe("false");
  expect(container.querySelector("#experience .v2-section-intro p").textContent).toContain("I’m a Toronto-based software engineer and consultant.");
  expect(Array.from(container.querySelectorAll(".v2-nav a"), (link) => link.getAttribute("href"))).toEqual([
    "#top",
    "#experience",
    "#off-duty",
    "#consulting",
    "#contact",
  ]);
  expect(Array.from(container.querySelectorAll("main > section"), (section) => section.id)).toEqual([
    "top",
    "experience",
    "off-duty",
    "consulting",
    "contact",
  ]);
  expect(container.querySelector('a[href*="version=1"]')).toBeNull();
  expect(container.querySelector(".v2-wordmark-mark img").getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  expect(container.querySelector(".v2-hero-art img").getAttribute("src")).toBe("/v2/mascot/bee-coding-still.webp");
  expect(container.querySelector(".v2-hero-art img").getAttribute("loading")).toBe("eager");
  expect(container.querySelector('.v2-hero-actions a[href="#consulting"]').textContent.trim()).toBe("Consulting");

  cleanup(container);
});

it("uses the original wordmark avatar if the motion-only greeting fails to load", () => {
  const container = renderV2();
  const mark = container.querySelector(".v2-wordmark-mark");
  const source = mark.querySelector("source");
  expect(source.getAttribute("media")).toBe("(prefers-reduced-motion: no-preference)");
  expect(source.getAttribute("srcset")).toBe("/v2/mascot/bee-avatar-wave.gif");

  act(() => { mark.querySelector("img").dispatchEvent(new Event("error")); });
  expect(mark.querySelector("source")).toBeNull();
  expect(mark.querySelector("img").getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  cleanup(container);
});

it("aligns a partly obscured keyboard target below the measured header", () => {
  const container = renderV2();
  try {
    const summary = container.querySelector("summary");
    summary.style.scrollMarginTop = "138px";
    summary.getBoundingClientRect = () => ({ top: 55, bottom: 135 });
    summary.scrollIntoView = vi.fn();
    act(() => { summary.focus(); });
    expect(summary.scrollIntoView).toHaveBeenCalledWith({ block: "start", behavior: "instant" });
  } finally {
    cleanup(container);
  }
});

it("moves focus to the main content when the skip link is activated", () => {
  const container = renderV2();
  const skipLink = container.querySelector(".v2-skip-link");
  const main = container.querySelector("#v2-main-content");
  const click = new MouseEvent("click", { bubbles: true, cancelable: true });

  act(() => {
    skipLink.dispatchEvent(click);
  });

  expect(click.defaultPrevented).toBe(true);
  expect(document.activeElement).toBe(main);

  cleanup(container);
});

it("keeps section navigation and the footer back-to-top link aligned with their destinations", () => {
  const container = renderV2();
  const experienceLink = container.querySelector('.v2-nav a[href="#experience"]');
  const topLink = container.querySelector(".v2-footer a[href='#top']");

  act(() => {
    experienceLink.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(container.querySelector('.v2-nav a[aria-current="location"]')).toBe(experienceLink);
  expect(container.querySelector(experienceLink.getAttribute("href"))).not.toBeNull();

  act(() => {
    topLink.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(container.querySelector('.v2-nav a[aria-current="location"]').getAttribute("href")).toBe("#top");
  expect(container.querySelector(topLink.getAttribute("href"))).not.toBeNull();

  cleanup(container);
});

it("keeps the current Okta role truthful and older career details discoverable", () => {
  const container = renderV2();

  const currentRole = container.querySelector(".v2-current-role");
  expect(currentRole.textContent).toContain("Okta");
  expect(currentRole.textContent).toContain("Senior Software Engineer");
  expect(currentRole.textContent).toContain("JUL 2025");
  expect(currentRole.textContent).not.toContain("at Okta since Jul 2025");
  expect(container.querySelectorAll(".v2-career-item")).toHaveLength(5);
  expect(container.textContent).toContain("PubSub job reliability");
  expect(container.textContent).not.toContain("BrokerBay outcomes");

  const details = container.querySelector(".v2-career-item");
  expect(details.querySelector("summary")).not.toBeNull();
  expect(details.querySelector(".v2-career-detail")).not.toBeNull();

  cleanup(container);
});

it("switches the selected off-duty interest and its matching mascot art", () => {
  const container = renderV2();
  const buttons = Array.from(container.querySelectorAll(".v2-interest-tab"));
  const story = container.querySelector(".v2-interest-story");
  const getArt = () => container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');

  expect(buttons.map((button) => button.textContent)).toEqual(["Coffee", "Snowboard", "Boss fights"]);
  expect(buttons.map((button) => button.getAttribute("aria-pressed"))).toEqual([
    "true",
    "false",
    "false",
  ]);
  expect(story.getAttribute("aria-live")).toBe("polite");
  expect(story.textContent).toContain("A small ritual.");
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");
  expect(getArt().getAttribute("alt")).toContain("pouring coffee");

  act(() => {
    buttons[1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(buttons.map((button) => button.getAttribute("aria-pressed"))).toEqual([
    "false",
    "true",
    "false",
  ]);
  expect(story.textContent).toContain("Find the clean line.");
  expect(story.textContent).toContain("cold air");
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
  expect(getArt().getAttribute("alt")).toContain("snowboarding");

  act(() => {
    buttons[2].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(buttons.map((button) => button.getAttribute("aria-pressed"))).toEqual([
    "false",
    "false",
    "true",
  ]);
  expect(story.textContent).toContain("One more attempt.");
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-parry-still.webp");
  expect(getArt().getAttribute("alt")).toContain("parrying a swordsman");
  expect(story.textContent).toContain("Sekiro");

  cleanup(container);
});

it("falls back once and remounts the next selected mascot after a load failure", () => {
  const container = renderV2();
  const buttons = Array.from(container.querySelectorAll(".v2-interest-tab"));
  const getArt = () => container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');

  act(() => {
    getArt().dispatchEvent(new Event("error"));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");

  act(() => {
    getArt().dispatchEvent(new Event("error"));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");

  act(() => {
    buttons[1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");

  act(() => {
    buttons[0].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");

  cleanup(container);
});

it("describes the hero bee avatar after the scene image falls back", () => {
  const container = renderV2();
  const hero = container.querySelector(".v2-hero-art img");

  act(() => {
    hero.dispatchEvent(new Event("error"));
  });

  expect(hero.getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  expect(hero.getAttribute("alt")).toBe("A bee avatar with round glasses and blue wings.");

  cleanup(container);
});

it("keeps the still while the typing animation loads and after an animation failure", () => {
  const media = Object.assign(new EventTarget(), { matches: false });
  vi.stubGlobal("matchMedia", () => media);
  vi.useFakeTimers({ toFake: ["requestAnimationFrame", "cancelAnimationFrame"] });
  const container = renderV2();
  try {
    const art = container.querySelector(".v2-hero-art");
    const loop = () => art.querySelector(".v2-hero-loop");
    expect(loop()).toBeNull();
    act(() => { art.querySelector(".v2-hero-still").dispatchEvent(new Event("load")); });
    expect(loop()).toBeNull();
    act(() => { vi.advanceTimersByTime(34); });
    expect(loop().getAttribute("src")).toBe("/v2/mascot/bee-coding-loop.webp");
    expect(art.hasAttribute("data-loop-visible")).toBe(false);
    act(() => { loop().dispatchEvent(new Event("load")); });
    expect(art.dataset.loopVisible).toBe("true");

    act(() => { loop().dispatchEvent(new Event("error")); });
    expect(loop()).toBeNull();
    expect(art.hasAttribute("data-loop-visible")).toBe(false);
    expect(art.querySelector("img").getAttribute("src")).toBe("/v2/mascot/bee-coding-still.webp");
  } finally {
    cleanup(container);
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});

it("does not mount the typing animation with reduced motion and removes it if the preference changes", () => {
  const media = Object.assign(new EventTarget(), { matches: true });
  vi.stubGlobal("matchMedia", () => media);
  vi.useFakeTimers({ toFake: ["requestAnimationFrame", "cancelAnimationFrame"] });
  const container = renderV2();
  try {
    const art = container.querySelector(".v2-hero-art");
    const updateMotion = (matches) => act(() => {
      media.matches = matches;
      media.dispatchEvent(new Event("change"));
    });

    act(() => {
      art.querySelector(".v2-hero-still").dispatchEvent(new Event("load"));
      vi.advanceTimersByTime(34);
    });
    expect(art.querySelector(".v2-hero-loop")).toBeNull();
    updateMotion(false);
    act(() => { vi.advanceTimersByTime(34); });
    expect(art.querySelector(".v2-hero-loop")).not.toBeNull();
    updateMotion(true);
    expect(art.querySelector(".v2-hero-loop")).toBeNull();
  } finally {
    cleanup(container);
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});

it("describes an interest fallback as an avatar and restores the selected scene description", () => {
  const container = renderV2();
  const buttons = container.querySelectorAll(".v2-interest-tab");
  const getArt = () => container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');

  act(() => {
    getArt().dispatchEvent(new Event("error"));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  expect(getArt().getAttribute("alt")).toBe("A bee avatar with round glasses and blue wings.");

  act(() => {
    buttons[1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  const outgoing = container.querySelector('.v2-interest-art img[aria-hidden="true"]');
  expect(outgoing.getAttribute("alt")).toBe("");
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
  expect(getArt().getAttribute("alt")).toBe("A matte 3D bee in a red check jacket snowboarding through a carved turn");

  cleanup(container);
});

it("keeps a failed outgoing interest image decorative during a transition", () => {
  const container = renderV2();
  const buttons = container.querySelectorAll(".v2-interest-tab");

  act(() => {
    buttons[1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  const outgoing = container.querySelector('.v2-interest-art img[aria-hidden="true"]');
  const incoming = container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');
  expect(outgoing).not.toBeNull();
  expect(outgoing.getAttribute("alt")).toBe("");

  act(() => {
    outgoing.dispatchEvent(new Event("error"));
  });

  expect(outgoing.getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  expect(outgoing.getAttribute("aria-hidden")).toBe("true");
  expect(outgoing.getAttribute("alt")).toBe("");
  expect(incoming.getAttribute("alt")).toBe("A matte 3D bee in a red check jacket snowboarding through a carved turn");

  cleanup(container);
});

it("crossfades from the loaded outgoing art while keeping one accessible active image", () => {
  vi.useFakeTimers();
  const container = renderV2();
  const button = container.querySelectorAll(".v2-interest-tab")[1];

  act(() => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  const outgoing = container.querySelector('.v2-interest-art img[aria-hidden="true"]');
  const incoming = container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');
  expect(outgoing).not.toBeNull();
  expect(outgoing.getAttribute("alt")).toBe("");
  expect(incoming.getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
  expect(incoming.getAttribute("alt")).toContain("snowboarding");
  expect(incoming.className).toContain("v2-interest-art-image--incoming");

  act(() => {
    incoming.dispatchEvent(new Event("load"));
  });

  expect(incoming.className).toContain("v2-interest-art-image--ready");

  act(() => {
    vi.advanceTimersByTime(300);
  });

  expect(container.querySelectorAll(".v2-interest-art img")).toHaveLength(1);
  expect(container.querySelector('.v2-interest-art img:not([aria-hidden="true"])').getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");

  cleanup(container);
  vi.useRealTimers();
});

it("lets the latest rapid interest selection win", () => {
  const container = renderV2();
  const buttons = container.querySelectorAll(".v2-interest-tab");

  act(() => {
    buttons[1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
    buttons[2].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(buttons[0].getAttribute("aria-pressed")).toBe("false");
  expect(buttons[1].getAttribute("aria-pressed")).toBe("false");
  expect(buttons[2].getAttribute("aria-pressed")).toBe("true");
  expect(container.querySelector(".v2-interest-story").textContent).toContain("One more attempt.");
  expect(container.querySelector('.v2-interest-art img:not([aria-hidden="true"])').getAttribute("src")).toBe("/v2/mascot/bee-parry-still.webp");
  expect(container.querySelectorAll(".v2-interest-art img")).toHaveLength(2);
  expect(container.querySelector('.v2-interest-art img[aria-hidden="true"]').getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");

  cleanup(container);
});

it("updates immediately without a lingering outgoing image when reduced motion is preferred", () => {
  const previousMatchMedia = window.matchMedia;
  window.matchMedia = () => ({
    matches: true,
    media: "(prefers-reduced-motion: reduce)",
    addListener: () => {},
    removeListener: () => {},
  });

  const container = renderV2();
  const button = container.querySelectorAll(".v2-interest-tab")[1];

  act(() => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  const active = container.querySelector('.v2-interest-art img:not([aria-hidden="true"])');
  expect(container.querySelectorAll(".v2-interest-art img")).toHaveLength(1);
  expect(active.getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
  expect(active.getAttribute("alt")).toContain("snowboarding");

  cleanup(container);
  window.matchMedia = previousMatchMedia;
});

it("keeps contact routes functional and avoids invented proof", () => {
  const container = renderV2();

  expect(container.querySelector('a[href="mailto:jason.yfyau@gmail.com"]')).not.toBeNull();
  const github = container.querySelector('a[href="https://github.com/yfyau"]');
  const linkedin = container.querySelector('a[href="https://www.linkedin.com/in/yfyau/"]');
  expect(github.getAttribute("target")).toBe("_blank");
  expect(github.getAttribute("rel")).toBe("noopener noreferrer");
  expect(linkedin.getAttribute("target")).toBe("_blank");
  expect(linkedin.getAttribute("rel")).toBe("noopener noreferrer");
  expect(container.textContent).not.toContain("testimonials");
  expect(container.textContent).not.toContain("guaranteed");
  expect(container.querySelectorAll("h1")).toHaveLength(1);
  expect(container.querySelectorAll("h2")).toHaveLength(4);

  cleanup(container);
});

it("renders decorative arrows and the selected interest check as hidden SVG paths", () => {
  const container = renderV2();
  expect(container.textContent).not.toMatch(/[\u2190-\u21ff✓]/);
  expect(container.querySelectorAll("svg.v2-icon").length).toBeGreaterThan(5);
  container.querySelectorAll("svg.v2-icon").forEach((icon) => {
    expect(icon.getAttribute("aria-hidden")).toBe("true");
    expect(icon.getAttribute("focusable")).toBe("false");
    expect(icon.querySelector("path")).not.toBeNull();
  });
  expect(container.querySelector('.v2-interest-tab[aria-pressed="true"] svg')).not.toBeNull();
  cleanup(container);
});

it.each([800, 1200])("marks Contact at page bottom and restores Service above it at height %i", (height) => {
  const oldHeight = window.innerHeight;
  const oldScrollY = window.scrollY;
  const oldScrollHeight = Object.getOwnPropertyDescriptor(document.documentElement, "scrollHeight");
  const ranges = { top: [0, 600], experience: [600, 1200], "off-duty": [1200, 1800], consulting: [1800, 3200], contact: [3200, 3500] };
  window.innerHeight = height;
  window.scrollY = 3500 - height;
  Object.defineProperty(document.documentElement, "scrollHeight", { configurable: true, value: 3500 });
  const bounds = vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function () {
    if (this.classList.contains("v2-header")) return { top: 0, bottom: 80, height: 80 };
    const range = ranges[this.id] || [0, 0];
    return { top: range[0] - window.scrollY, bottom: range[1] - window.scrollY, height: range[1] - range[0] };
  });
  let pendingFrame;
  const requestFrame = vi.spyOn(window, "requestAnimationFrame").mockImplementation((callback) => {
    pendingFrame = callback;
    return 1;
  });
  const container = renderV2();
  try {
    expect(container.querySelector('.v2-nav a[aria-current="location"]').getAttribute("href")).toBe("#contact");
    act(() => {
      window.scrollY -= 100;
      window.dispatchEvent(new Event("scroll"));
      pendingFrame(0);
    });
    expect(container.querySelector('.v2-nav a[aria-current="location"]').getAttribute("href")).toBe("#consulting");
    act(() => {
      window.scrollY += 100;
      window.dispatchEvent(new Event("scroll"));
      pendingFrame(0);
    });
    expect(container.querySelector('.v2-nav a[aria-current="location"]').getAttribute("href")).toBe("#contact");
  } finally {
    cleanup(container);
    bounds.mockRestore();
    requestFrame.mockRestore();
    window.innerHeight = oldHeight;
    window.scrollY = oldScrollY;
    if (oldScrollHeight) Object.defineProperty(document.documentElement, "scrollHeight", oldScrollHeight);
    else delete document.documentElement.scrollHeight;
  }
});

it("prerenders only the interest still, without a video or motion-dependent source", () => {
  const container = document.createElement("div");
  container.innerHTML = ReactDOMServer.renderToString(<PortfolioV2 />);
  const art = container.querySelector(".v2-interest-art");
  expect(art.children).toHaveLength(1);
  expect(art.querySelector("img").getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");
  expect(container.innerHTML).not.toMatch(/\.mp4|-loop\.webp/);
});

it("asks again for a prerendered interest still that failed before hydration", () => {
  const container = document.createElement("div");
  container.innerHTML = ReactDOMServer.renderToString(<PortfolioV2 />);
  document.body.appendChild(container);
  const still = container.querySelector(".v2-interest-art img");
  const setSource = vi.fn();
  Object.defineProperty(still, "complete", { value: true });
  Object.defineProperty(still, "src", { set: setSource });
  try {
    act(() => { ReactDOM.hydrate(<PortfolioV2 />, container); });
    expect(container.querySelector(".v2-interest-art img")).toBe(still);
    expect(setSource).toHaveBeenCalledWith("/v2/mascot/bee-latte-still.webp");
    act(() => { still.dispatchEvent(new Event("error")); });
    expect(setSource).toHaveBeenLastCalledWith("/v2/mascot/bee-avatar.webp");
    expect(still.getAttribute("alt")).toBe("A bee avatar with round glasses and blue wings.");
  } finally {
    cleanup(container);
  }
});

it("mounts the interest video only once the card is near the viewport", () => {
  const view = renderInterestVideo();
  try {
    expect(view.observer.options.rootMargin).toBe("200px 0px");
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");
    expect(view.videos()).toHaveLength(0);
    view.intersect(false);
    expect(view.videos()).toHaveLength(0);
    expect(view.container.innerHTML).not.toContain(".mp4");

    view.intersect(true);
    const [video] = view.videos();
    expect(view.videos()).toHaveLength(1);
    expect(view.observer.connected).toBe(false);
    expect(video.getAttribute("src")).toBe("/v2/mascot/bee-latte-loop.mp4");
    expect(video.muted).toBe(true);
    expect(video.hasAttribute("muted")).toBe(true);
    expect(video.autoplay).toBe(true);
    expect(video.loop).toBe(true);
    expect(video.hasAttribute("playsinline")).toBe(true);
    expect(video.getAttribute("aria-hidden")).toBe("true");
    expect(view.playSpy).toHaveBeenCalledTimes(1);

    // The still covers the card until frames are really playing.
    expect(video.className).not.toContain("v2-interest-art-video--playing");
    view.fire(video, "playing");
    expect(video.className).toContain("v2-interest-art-video--playing");
    expect(view.still().getAttribute("alt")).toBe("A matte 3D bee pouring coffee into latte art");
  } finally {
    cleanup(view.container);
    view.restore();
  }
});

it("crossfades to the next interest and keeps its playing video mounted", () => {
  vi.useFakeTimers();
  const view = renderInterestVideo();
  try {
    view.intersect(true);
    const [latte] = view.videos();
    view.fire(latte, "playing");

    [[1, "snowboard-carve"], [2, "parry"], [0, "latte"]].forEach(([index, name]) => {
      const [previous] = view.videos();
      view.select(view.tabs[index]);
      const [outgoing, incoming] = view.videos();
      expect(view.videos()).toHaveLength(2);
      expect(outgoing).toBe(previous);
      expect(outgoing.className).toContain("v2-interest-art-image--visible");
      expect(incoming.getAttribute("src")).toBe(`/v2/mascot/bee-${name}-loop.mp4`);
      expect(incoming.className).toContain("v2-interest-art-image--incoming");
      expect(incoming.className).not.toContain("v2-interest-art-image--ready");

      view.fire(view.still(), "load");
      expect(incoming.className).toContain("v2-interest-art-image--ready");
      expect(outgoing.className).toContain("v2-interest-art-image--leaving");
      view.fire(incoming, "playing");
      act(() => { vi.advanceTimersByTime(300); });

      // The same element must survive, or the video would restart after each crossfade.
      expect(view.videos()).toEqual([incoming]);
      expect(view.videos()[0]).toBe(incoming);
      expect(incoming.className).toContain("v2-interest-art-image--visible");
      expect(incoming.className).toContain("v2-interest-art-video--playing");
      expect(view.still().getAttribute("src")).toBe(`/v2/mascot/bee-${name}-still.webp`);
    });
  } finally {
    cleanup(view.container);
    view.restore();
    vi.useRealTimers();
  }
});

it("finishes on the latest interest when switching back during a crossfade", () => {
  vi.useFakeTimers();
  const view = renderInterestVideo();
  try {
    view.intersect(true);
    const leavingStill = view.still();
    view.select(view.tabs[1]);
    const staleStill = view.still();
    view.fire(staleStill, "load");
    act(() => { vi.advanceTimersByTime(100); });

    // The first coffee layer is still leaving, so a fresh one must report its own load.
    view.select(view.tabs[0]);
    expect(view.still()).not.toBe(staleStill);
    expect(view.still()).not.toBe(leavingStill);
    view.fire(staleStill, "load");
    expect(view.still().className).not.toContain("v2-interest-art-image--ready");
    view.fire(view.still(), "load");
    act(() => { vi.advanceTimersByTime(300); });

    expect(view.art.querySelectorAll("img")).toHaveLength(1);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");
    expect(view.videos().map((video) => video.getAttribute("src"))).toEqual(["/v2/mascot/bee-latte-loop.mp4"]);
  } finally {
    cleanup(view.container);
    view.restore();
    vi.useRealTimers();
  }
});

it("keeps the still after a video error, then the avatar if the still fails too", () => {
  const view = renderInterestVideo();
  try {
    view.intersect(true);
    view.fire(view.videos()[0], "playing");
    view.fire(view.videos()[0], "error");
    expect(view.videos()).toHaveLength(0);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");
    expect(view.still().getAttribute("alt")).toContain("pouring coffee");

    view.fire(view.still(), "error");
    expect(view.videos()).toHaveLength(0);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
    expect(view.still().getAttribute("alt")).toBe("A bee avatar with round glasses and blue wings.");

    // A failure belongs to one layer: the next interest still gets its video.
    view.select(view.tabs[2]);
    expect(view.videos().map((video) => video.getAttribute("src"))).toEqual(["/v2/mascot/bee-parry-loop.mp4"]);
  } finally {
    cleanup(view.container);
    view.restore();
  }
});

it("keeps the still when the browser refuses to play and stays quiet after unmounting", async () => {
  const rejections = [];
  const view = renderInterestVideo({ play: () => new Promise((_resolve, reject) => { rejections.push(reject); }) });
  const errors = vi.spyOn(console, "error").mockImplementation(() => {});
  const settle = (name) => act(async () => { rejections.pop()(new DOMException("play() rejected", name)); });
  try {
    view.intersect(true);
    // The browser may resume an interrupted play(), so that is not a refusal.
    await settle("AbortError");
    expect(view.videos()).toHaveLength(1);

    view.setReduced(true);
    view.setReduced(false);
    await settle("NotAllowedError");
    expect(view.videos()).toHaveLength(0);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-latte-still.webp");

    view.select(view.tabs[1]);
    expect(view.videos()).toHaveLength(1);
    view.setReduced(true);
    await settle("NotAllowedError");
    expect(errors).not.toHaveBeenCalled();
  } finally {
    cleanup(view.container);
    errors.mockRestore();
    view.restore();
  }
});

it("shows only interest stills with reduced motion and follows a live preference change", () => {
  const view = renderInterestVideo({ reduced: true });
  try {
    view.intersect(true);
    expect(view.videos()).toHaveLength(0);
    view.select(view.tabs[1]);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
    expect(view.container.innerHTML).not.toMatch(/\.mp4|bee-(latte|parry|snowboard-carve)-loop/);
    expect(view.playSpy).not.toHaveBeenCalled();

    view.setReduced(false);
    expect(view.videos().map((video) => video.getAttribute("src"))).toEqual(["/v2/mascot/bee-snowboard-carve-loop.mp4"]);
    view.setReduced(true);
    expect(view.videos()).toHaveLength(0);
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-still.webp");
  } finally {
    cleanup(view.container);
    view.restore();
  }
});

it("lets a failed interest still fall back to the avatar with reduced motion", () => {
  const view = renderInterestVideo({ reduced: true });
  try {
    view.fire(view.still(), "error");
    expect(view.art.querySelector("source")).toBeNull();
    expect(view.still().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  } finally {
    cleanup(view.container);
    view.restore();
  }
});
