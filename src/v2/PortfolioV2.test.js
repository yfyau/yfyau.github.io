import React from "react";
import ReactDOM from "react-dom";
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
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-latte-loop.webp");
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
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");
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
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-parry-loop.webp");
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

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");

  act(() => {
    buttons[0].dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });

  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-latte-loop.webp");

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
  expect(getArt().getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");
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
  expect(incoming.getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");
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
  expect(container.querySelector('.v2-interest-art img:not([aria-hidden="true"])').getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");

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
  expect(container.querySelector('.v2-interest-art img:not([aria-hidden="true"])').getAttribute("src")).toBe("/v2/mascot/bee-parry-loop.webp");
  expect(container.querySelectorAll(".v2-interest-art img")).toHaveLength(2);
  expect(container.querySelector('.v2-interest-art img[aria-hidden="true"]').getAttribute("src")).toBe("/v2/mascot/bee-latte-loop.webp");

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
  expect(active.getAttribute("src")).toBe("/v2/mascot/bee-snowboard-carve-loop.webp");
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

it("offers a still for reduced motion and lets a failed loop fall back to the avatar", () => {
  const container = renderV2();
  const art = () => container.querySelector(".v2-interest-art img");
  const source = () => container.querySelector(".v2-interest-art source");

  expect(source().getAttribute("media")).toBe("(prefers-reduced-motion: reduce)");
  expect(source().getAttribute("srcset")).toBe("/v2/mascot/bee-latte-still.webp");

  act(() => {
    art().dispatchEvent(new Event("error"));
  });

  expect(source()).toBeNull();
  expect(art().getAttribute("src")).toBe("/v2/mascot/bee-avatar.webp");
  cleanup(container);
});
