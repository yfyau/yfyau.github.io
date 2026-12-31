import React from "react";

import "./PortfolioV2.css";
import FlyingBee, { BeeFlightProvider } from "./FlyingBee";
const { useEffect, useRef, useState } = React;

const MascotAvatar = "/v2/mascot/bee-avatar.webp";
const MascotAvatarAlt = "A bee avatar with round glasses and blue wings.";
const MascotGreeting = "/v2/mascot/bee-avatar-wave.gif";
const HeroBee = "/v2/mascot/bee-coding-still.webp";
const HeroBeeLoop = "/v2/mascot/bee-coding-loop.webp";

const interestAssets = {
  snowboarding: {
    src: "/v2/mascot/bee-snowboard-carve-still.webp",
    video: "/v2/mascot/bee-snowboard-carve-loop.mp4",
    alt: "A matte 3D bee in a red check jacket snowboarding through a carved turn",
  },
  games: {
    src: "/v2/mascot/bee-parry-still.webp",
    video: "/v2/mascot/bee-parry-loop.mp4",
    alt: "A matte 3D bee parrying a swordsman on a bridge at sunset",
  },
  coffee: {
    src: "/v2/mascot/bee-latte-still.webp",
    video: "/v2/mascot/bee-latte-loop.mp4",
    alt: "A matte 3D bee pouring coffee into latte art",
  },
};

const INTEREST_TRANSITION_MS = 300;

// The id keeps each layer's elements mounted through a crossfade and unique across selections.
const createInterestImage = (key, id) => ({
  id,
  key,
  ...interestAssets[key],
});

const prefersReducedMotion = () => (
  typeof window !== "undefined" &&
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches
);

const watchReducedMotion = (onChange) => {
  if (typeof window.matchMedia !== "function") return undefined;
  const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
  const syncMotion = () => onChange(preference.matches);
  syncMotion();
  if (preference.addEventListener) {
    preference.addEventListener("change", syncMotion);
    return () => preference.removeEventListener("change", syncMotion);
  }
  preference.addListener?.(syncMotion);
  return () => preference.removeListener?.(syncMotion);
};

const sections = [
  { id: "top", label: "Home" },
  { id: "experience", label: "Experience" },
  { id: "off-duty", label: "About" },
  { id: "consulting", label: "Service" },
  { id: "contact", label: "Contact" },
];

const experience = [
  {
    period: "2022 - 2025",
    role: "Full-Stack Engineer",
    company: "BrokerBay",
    summary:
      "Owned product and platform work across web, mobile, distributed processing, and developer experience.",
    outcomes: [
      "Improved PubSub job reliability from 99% to 99.99% while supporting more than 4.5 million daily events.",
      "Built tracing with New Relic that cut root-cause analysis time by 50%.",
      "Moved parallel test runners to GCP and reduced CI cost by 20%.",
    ],
  },
  {
    period: "2020 - 2021",
    role: "Senior Programmer",
    company: "Hundsun Ayers",
    summary:
      "Built mobile trading products and integrations across Flutter, Android, WebSocket, SAML, and CI/CD.",
    outcomes: [
      "Re-architected a stock-trading app and improved render frame rate by 55%.",
      "Delivered secure mobile features and backend integrations for brokerage products.",
    ],
  },
  {
    period: "2019 - 2020",
    role: "Software Engineer",
    company: "Freelance",
    summary:
      "Developed MERN mobile products and modernized the KMB Duty Registration System.",
  },
  {
    period: "2019",
    role: "Business Services Officer",
    company: "Bank of East Asia",
    summary:
      "Built RPA solutions with UiPath to automate internal workflows and documented requirements across departments.",
  },
  {
    period: "2017 - 2018",
    role: "Part-Time Software Engineer",
    company: "Future Solutions Laboratory",
    summary:
      "Moved the KMB admin dashboard from PowerBuilder to React and built an HKUST course-review system with AngularJS.",
  },
];

const interests = {
  coffee: {
    label: "Coffee",
    heading: "A small ritual.",
    copy: "Coffee is one of my favourite small rituals.",
  },
  snowboarding: {
    label: "Snowboard",
    heading: "Find the clean line.",
    copy: "Snowboarding is a clean line, cold air, and always one more run.",
  },
  games: {
    label: "Boss fights",
    heading: "One more attempt.",
    copy: "Sekiro is my signature pick. Learning a hard boss is half the fun.",
  },
};

const interestKeys = Object.keys(interests);

const iconPaths = {
  arrow: "M7 17 17 7 M7 7h10v10",
  down: "M7 7 17 17 M7 17h10V7",
  up: "M12 19V5 M5 12l7-7 7 7",
  turn: "M6 3v14h12 M13 12l5 5-5 5",
  check: "m5 12 4 4 10-10",
};

function Icon({ name = "arrow" }) {
  return (
    <svg className="v2-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true" focusable="false">
      <path d={iconPaths[name]} />
    </svg>
  );
}

function WordmarkMascot() {
  const [greetingFailed, setGreetingFailed] = useState(false);
  const avatarRef = useRef(null);

  useEffect(() => {
    const avatar = avatarRef.current;
    // The prerendered GIF may fail before React attaches the error handler.
    if (avatar.complete && !avatar.naturalWidth && avatar.currentSrc.endsWith(MascotGreeting)) {
      setGreetingFailed(true);
    }
  }, []);

  return (
    <span className="v2-wordmark-mark" aria-hidden="true">
      <picture>
        {!greetingFailed && (
          <source media="(prefers-reduced-motion: no-preference)" srcSet={MascotGreeting} type="image/gif" />
        )}
        <img ref={avatarRef} src={MascotAvatar} alt="" width="256" height="256" onError={() => setGreetingFailed(true)} />
      </picture>
    </span>
  );
}

// Covers the still only while it really plays, so a blocked or failed video leaves the still.
function InterestVideo({ src, className }) {
  const videoRef = useRef(null);
  const [playback, setPlayback] = useState("loading");

  useEffect(() => {
    const video = videoRef.current;
    let active = true;
    // React 16 omits the muted attribute, which some browsers need for autoplay.
    video.defaultMuted = true;
    video.muted = true;
    video.play()?.catch((error) => {
      // An interrupted play() can still resume; the still stays until it does.
      if (active && error.name !== "AbortError") setPlayback("failed");
    });
    return () => { active = false; };
  }, []);

  if (playback === "failed") return null;
  return (
    <video
      ref={videoRef}
      className={`${className} v2-interest-art-video${playback === "playing" ? " v2-interest-art-video--playing" : ""}`}
      src={src}
      aria-hidden="true"
      width="924"
      height="692"
      autoPlay
      muted
      loop
      playsInline
      onPlaying={() => setPlayback("playing")}
      onError={() => setPlayback("failed")}
    />
  );
}

function HeroMascot() {
  const posterRef = useRef(null);
  const [posterFailed, setPosterFailed] = useState(false);
  const [posterSettled, setPosterSettled] = useState(false);
  const [motionAllowed, setMotionAllowed] = useState(false);
  const [loopRequested, setLoopRequested] = useState(false);
  const [animation, setAnimation] = useState("loading");

  useEffect(() => {
    const poster = posterRef.current;
    // The prerendered image may finish before React attaches its handlers.
    if (!poster.complete) return;
    if (poster.naturalWidth || posterFailed) setPosterSettled(true);
    else setPosterFailed(true);
  }, [posterFailed]);

  useEffect(() => watchReducedMotion((reduced) => {
    setMotionAllowed(!reduced);
    if (reduced) setAnimation((current) => current === "ready" ? "loading" : current);
  }), []);

  useEffect(() => {
    if (!posterSettled || !motionAllowed || loopRequested) return;
    let frame;
    const cancelRequest = () => window.cancelAnimationFrame(frame);
    const requestAfterPaint = () => {
      cancelRequest();
      // Give the browser a rendering opportunity with the still before loading the loop.
      frame = window.requestAnimationFrame(() => {
        frame = window.requestAnimationFrame(() => setLoopRequested(true));
      });
    };

    if (!window.IntersectionObserver) {
      requestAfterPaint();
      return cancelRequest;
    }

    const observer = new window.IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) requestAfterPaint();
      else cancelRequest();
    });
    observer.observe(posterRef.current);
    return () => {
      observer.disconnect();
      cancelRequest();
    };
  }, [loopRequested, motionAllowed, posterSettled]);

  const showLoop = loopRequested && motionAllowed && animation !== "failed";
  const loopVisible = showLoop && animation === "ready";

  return (
    <div className="v2-hero-art" data-loop-visible={loopVisible ? "true" : undefined}>
      <img
        className="v2-hero-still"
        ref={posterRef}
        src={posterFailed ? MascotAvatar : HeroBee}
        alt={posterFailed ? MascotAvatarAlt : "A matte 3D bee coding at a laptop"}
        width="1088"
        height="1088"
        loading="eager"
        fetchpriority="high"
        onLoad={() => setPosterSettled(true)}
        onError={() => {
          if (posterFailed) setPosterSettled(true);
          else setPosterFailed(true);
        }}
      />
      {showLoop && (
        <img
          className="v2-hero-loop"
          src={HeroBeeLoop}
          alt=""
          aria-hidden="true"
          width="1088"
          height="1088"
          fetchpriority="low"
          onLoad={() => setAnimation("ready")}
          onError={() => setAnimation("failed")}
        />
      )}
    </div>
  );
}

function PortfolioV2({ initialYear = new Date().getFullYear() }) {
  // Build output and the first browser render must share the same state.
  const [activeSection, setActiveSection] = useState("top");
  const [displayYear, setDisplayYear] = useState(initialYear);

  useEffect(() => {
    setDisplayYear(new Date().getFullYear());
  }, []);
  const [selectedInterest, setSelectedInterest] = useState("coffee");
  const [interestImage, setInterestImage] = useState(() => ({
    visible: createInterestImage("coffee", 0),
    incoming: null,
    phase: "idle",
  }));
  const [interestNear, setInterestNear] = useState(false);
  const [motionAllowed, setMotionAllowed] = useState(false);
  const interestArtRef = useRef(null);
  const interestImageIdRef = useRef(0);
  const rootRef = useRef(null);
  const mainRef = useRef(null);
  const interestTransitionTimerRef = useRef(null);
  const selected = interests[selectedInterest];

  const clearInterestTransitionTimer = () => {
    if (interestTransitionTimerRef.current !== null) {
      window.clearTimeout(interestTransitionTimerRef.current);
      interestTransitionTimerRef.current = null;
    }
  };

  useEffect(() => () => {
    clearInterestTransitionTimer();
  }, []);

  useEffect(() => {
    if (interestImage.phase !== "entering" || !interestImage.incoming) return undefined;

    const transitionId = interestImage.incoming.id;
    interestTransitionTimerRef.current = window.setTimeout(() => {
      setInterestImage((current) => {
        if (
          current.phase !== "entering" ||
          !current.incoming ||
          current.incoming.id !== transitionId
        ) {
          return current;
        }
        return {
          visible: current.incoming,
          incoming: null,
          phase: "idle",
        };
      });
      interestTransitionTimerRef.current = null;
    }, INTEREST_TRANSITION_MS);

    return clearInterestTransitionTimer;
  }, [interestImage.phase, interestImage.incoming]);

  useEffect(() => watchReducedMotion((reduced) => setMotionAllowed(!reduced)), []);

  useEffect(() => {
    const still = interestArtRef.current.querySelector("img");
    // The prerendered still may fail before React attaches its handlers; ask again so they see it.
    if (still.complete && !still.naturalWidth) still.src = still.getAttribute("src");
  }, []);

  useEffect(() => {
    if (!window.IntersectionObserver) {
      setInterestNear(true);
      return undefined;
    }
    const observer = new window.IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      setInterestNear(true);
      observer.disconnect();
    }, { rootMargin: "200px 0px" });
    observer.observe(interestArtRef.current);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return undefined;

    const sectionElements = sections
      .map((section) => root.querySelector(`#${section.id}`))
      .filter(Boolean);
    const header = root.querySelector(".v2-header");
    let observer = null;
    let scrollFrame = null;
    const getReadingLine = () => Math.min(
      Math.max(header.getBoundingClientRect().height + 24, window.innerHeight * 0.28),
      window.innerHeight - 1
    );
    const markVisibleSection = () => {
      const contact = sectionElements.find((section) => section.id === "contact");
      const contactRect = contact && contact.getBoundingClientRect();
      const scrollHeight = (document.scrollingElement || document.documentElement).scrollHeight;
      const atBottom = Math.ceil(window.scrollY + window.innerHeight) >= scrollHeight - 2;
      if (atBottom && contactRect && contactRect.top < window.innerHeight &&
        contactRect.bottom > header.getBoundingClientRect().height) {
        setActiveSection("contact");
        return;
      }
      const line = getReadingLine();
      const current = sectionElements.find((section) => {
        const rect = section.getBoundingClientRect();
        return rect.top <= line && rect.bottom > line;
      });
      if (current) setActiveSection(current.id);
    };
    const handleScroll = () => {
      if (scrollFrame !== null) return;
      scrollFrame = window.requestAnimationFrame(() => {
        scrollFrame = null;
        markVisibleSection();
      });
    };
    const updateLayout = () => {
      // A negative sticky top tucks part of the header away, so only the rest covers content.
      const tucked = Math.min(parseFloat(window.getComputedStyle(header).top) || 0, 0);
      root.style.setProperty("--v2-header-offset", `${header.getBoundingClientRect().height + tucked + 16}px`);
      if (observer) observer.disconnect();
      markVisibleSection();
      if (window.IntersectionObserver) {
        const line = getReadingLine();
        observer = new window.IntersectionObserver(markVisibleSection, {
          rootMargin: `-${Math.max(0, line - 4)}px 0px -${Math.max(0, window.innerHeight - line)}px 0px`,
          threshold: 0,
        });
        sectionElements.forEach((section) => observer.observe(section));
      }
    };
    updateLayout();
    const resizeObserver = window.ResizeObserver ? new window.ResizeObserver(updateLayout) : null;
    if (resizeObserver) resizeObserver.observe(header);
    window.addEventListener("resize", updateLayout);
    window.addEventListener("scroll", handleScroll, { passive: true });
    const target = sectionElements.find((section) => `#${section.id}` === window.location.hash);
    const frame = target && target.scrollIntoView ? window.requestAnimationFrame(() => {
      target.scrollIntoView({ behavior: "instant", block: "start" });
    }) : null;
    return () => {
      if (observer) observer.disconnect();
      if (resizeObserver) resizeObserver.disconnect();
      window.removeEventListener("resize", updateLayout);
      window.removeEventListener("scroll", handleScroll);
      if (scrollFrame !== null) window.cancelAnimationFrame(scrollFrame);
      if (frame !== null) window.cancelAnimationFrame(frame);
    };
  }, []);

  const focusMainContent = (event) => {
    event.preventDefault();
    if (mainRef.current) mainRef.current.focus();
  };

  const handleNavClick = (id) => {
    setActiveSection(id);
  };

  const handleInterestSelect = (key) => {
    setSelectedInterest(key);
    clearInterestTransitionTimer();
    interestImageIdRef.current += 1;
    const nextImage = createInterestImage(key, interestImageIdRef.current);

    setInterestImage((current) => {
      const currentImage = current.phase === "entering" && current.incoming
        ? current.incoming
        : current.visible;

      if (
        prefersReducedMotion() ||
        (currentImage.key === key && currentImage.src === nextImage.src)
      ) {
        return {
          visible: currentImage.key === key ? currentImage : nextImage,
          incoming: null,
          phase: "idle",
        };
      }

      return {
        visible: currentImage,
        incoming: nextImage,
        phase: "waiting",
      };
    });
  };

  const handleInterestImageLoad = (id) => {
    setInterestImage((current) => {
      if (
        current.phase !== "waiting" ||
        !current.incoming ||
        current.incoming.id !== id
      ) {
        return current;
      }
      return { ...current, phase: "entering" };
    });
  };

  const handleInterestImageError = (event, id) => {
    const image = event.currentTarget;
    if (
      image.dataset.mascotFallback === "true" ||
      image.getAttribute("src") === MascotAvatar
    ) return;
    image.dataset.mascotFallback = "true";
    if (image.getAttribute("aria-hidden") !== "true") image.alt = MascotAvatarAlt;
    image.src = MascotAvatar;
    setInterestImage((current) => {
      const updateSource = (candidate) => (
        candidate && candidate.id === id
          ? { ...candidate, src: MascotAvatar, alt: MascotAvatarAlt }
          : candidate
      );
      return {
        ...current,
        visible: updateSource(current.visible),
        incoming: updateSource(current.incoming),
      };
    });
  };

  return (
    <div className="v2-site" ref={rootRef}>
      <a className="v2-skip-link" href="#v2-main-content" onClick={focusMainContent}>
        Skip to content
      </a>

      <header className="v2-header">
        <a className="v2-wordmark" href="#top" aria-label="Jason Yau, back to top" onClick={() => handleNavClick("top")}>
          <WordmarkMascot />
          <span>Jason Yau</span>
        </a>

        <nav className="v2-nav" aria-label="Primary navigation">
          {sections.map((section) => (
            <a
              href={`#${section.id}`}
              key={section.id}
              aria-current={activeSection === section.id ? "location" : undefined}
              onClick={() => handleNavClick(section.id)}
            >
              {section.label}
            </a>
          ))}
        </nav>

      </header>

      <main id="v2-main-content" ref={mainRef} tabIndex="-1" onFocus={({ target }) => {
        if (target.matches(":is(a, button, summary):focus-visible") && target.scrollIntoView) {
          // "nearest" can leave a partially visible control behind the sticky header.
          const clearance = parseFloat(window.getComputedStyle(target).scrollMarginTop);
          const block = target.getBoundingClientRect().top < clearance ? "start" : "nearest";
          target.scrollIntoView({ block, behavior: "instant" });
        }
      }}>
        <BeeFlightProvider><section className="v2-hero" id="top" aria-labelledby="v2-hero-title">
          <div className="v2-hero-copy">
            <p className="v2-eyebrow">A CURIOUS MIND. A STUBBORN STREAK.</p>
            <h1 id="v2-hero-title">
              <span className="v2-hero-title-line">Hi, I’m </span><span className="v2-hero-title-line"><span className="v2-hero-name">Jason</span> Yau<span className="v2-title-dot">.</span></span>
            </h1>
            <p className="v2-hero-lead">
              The person bugs keep <span className="v2-hero-lead-ending">finding.<FlyingBee /></span>
            </p>
            <div className="v2-hero-actions">
              <a className="v2-button v2-button--ink" href="#experience">
                My experience <Icon name="down" />
              </a>
              <a className="v2-text-link" href="#consulting" onClick={() => handleNavClick("consulting")}>
                Consulting <Icon name="down" />
              </a>
            </div>
          </div>

          <div className="v2-hero-visual">
            <div className="v2-hero-sun" aria-hidden="true" />
            <HeroMascot />
          </div>
        </section></BeeFlightProvider>

        <section className="v2-experience v2-section" id="experience" aria-labelledby="v2-experience-title">
          <div className="v2-section-intro">
            <h2 id="v2-experience-title">Experience.</h2>
            <p>
              I’m a Toronto-based software engineer and consultant. From mobile products to distributed systems, I like figuring out how the pieces fit together.
            </p>
          </div>

          <article className="v2-current-role">
            <div className="v2-current-role-topline">
              <span>NOW</span>
              <span>JUL 2025 - PRESENT</span>
            </div>
            <div className="v2-current-role-main">
              <span className="v2-current-role-company">Okta</span>
              <h3>Senior Software Engineer</h3>
            </div>
          </article>

          <div className="v2-career-list" aria-label="Previous experience">
            {experience.map((job) => (
              <details className="v2-career-item" key={`${job.company}-${job.period}`}>
                <summary>
                  <span className="v2-career-period">{job.period}</span>
                  <span className="v2-career-role">
                    <strong>{job.role}</strong>
                    <em>{job.company}</em>
                  </span>
                  <span className="v2-career-toggle" aria-hidden="true">+</span>
                </summary>
                <div className="v2-career-detail">
                  <p>{job.summary}</p>
                  {job.outcomes && job.outcomes.length > 0 ? (
                    <ul>
                      {job.outcomes.map((outcome) => <li key={outcome}>{outcome}</li>)}
                    </ul>
                  ) : null}
                </div>
              </details>
            ))}
          </div>

          <p className="v2-education">B.E. Computer Engineering · Hong Kong University of Science and Technology · 2019</p>
        </section>

        <section className="v2-about v2-section" id="off-duty" aria-labelledby="v2-about-title">
          <div className="v2-about-intro">
            <h2 id="v2-about-title">Away from the keyboard.</h2>
            <p>Three reliable ways to reset the brain. Choose your own adventure.</p>
          </div>

          <div className="v2-interest-layout">
            <div className="v2-interest-tabs" role="group" aria-label="Interests outside work">
              {interestKeys.map((key) => (
                <button
                  className={`v2-interest-tab v2-interest-tab--${key}`}
                  key={key}
                  type="button"
                  aria-pressed={selectedInterest === key}
                  onClick={() => handleInterestSelect(key)}
                >
                  <span>{interests[key].label}</span>
                  <span aria-hidden="true">{selectedInterest === key ? <Icon name="check" /> : null}</span>
                </button>
              ))}
            </div>

            <article className={`v2-interest-story v2-interest-story--${selectedInterest}`} aria-live="polite">
              <div className="v2-interest-art" ref={interestArtRef}>
                {[interestImage.visible, interestImage.incoming].filter(Boolean).map((image) => {
                  const isIncoming = image === interestImage.incoming;
                  const isOutgoing = !isIncoming && Boolean(interestImage.incoming);
                  const isEntering = interestImage.phase === "entering";
                  const className = isIncoming
                    ? `v2-interest-art-image v2-interest-art-image--incoming${isEntering ? " v2-interest-art-image--ready" : ""}`
                    : `v2-interest-art-image v2-interest-art-image--visible${isOutgoing && isEntering ? " v2-interest-art-image--leaving" : ""}`;
                  return (
                    <React.Fragment key={image.id}>
                      <img
                        className={className}
                        src={image.src}
                        alt={isOutgoing ? "" : image.alt}
                        aria-hidden={isOutgoing ? "true" : undefined}
                        width="924"
                        height="693"
                        loading="lazy"
                        onLoad={() => handleInterestImageLoad(image.id)}
                        onError={(event) => handleInterestImageError(event, image.id)}
                      />
                      {interestNear && motionAllowed && image.src !== MascotAvatar ? (
                        <InterestVideo src={image.video} className={className} />
                      ) : null}
                    </React.Fragment>
                  );
                })}
              </div>
              <div className="v2-interest-copy">
                <h3>{selected.heading}</h3>
                <p>{selected.copy}</p>
              </div>
            </article>
          </div>
        </section>

        <section className="v2-service v2-section" id="consulting" aria-labelledby="v2-service-title">
          <div className="v2-service-intro">
            <p className="v2-eyebrow">CONSULTING</p>
            <h2 id="v2-service-title">Bring me the difficult part.</h2>
            <p>
              I help you put AI to work, turn promising prototypes into dependable products, and build custom software around real needs.
            </p>
          </div>

          <div className="v2-service-grid">
            <article className="v2-service-offer v2-service-offer--ai" id="workflow-automation">
              <span className="v2-service-anchor" id="ai-transformation" aria-hidden="true" />
              <h3>Practical AI Transformation</h3>
              <p>I find where AI can save time or improve your service, redesign the process, and build practical tools and automations you can use day to day.</p>
              <ul><li>Find opportunities</li><li>Improve workflows</li><li>Put AI to work</li></ul>
              <a className="v2-service-detail-link" href="/services/ai-transformation/">Explore this service <Icon /></a>
            </article>
            <article className="v2-service-offer v2-service-offer--prototype" id="systems-data-reliability">
              <span className="v2-service-anchor" id="prototype-to-product" aria-hidden="true" />
              <h3>From Prototype to Product</h3>
              <p>I review a fast-built prototype or an existing system, fix fragile parts, and make it more dependable and easier to maintain as it grows.</p>
              <ul><li>Review what matters</li><li>Fix weak points</li><li>Easier to maintain</li></ul>
              <a className="v2-service-detail-link" href="/services/prototype-to-product/">Explore this service <Icon /></a>
            </article>
            <article className="v2-service-offer v2-service-offer--product" id="mobile-app-development">
              <span className="v2-service-anchor" id="custom-digital-products" aria-hidden="true" />
              <h3>Custom Digital Products</h3>
              <p>I turn a specific need into a tailored web or mobile product, from understanding users and designing the experience to building and launching it.</p>
              <ul><li>Understand users</li><li>Tailored design</li><li>Web &amp; mobile</li></ul>
              <a className="v2-service-detail-link" href="/services/custom-digital-products/">Explore this service <Icon /></a>
            </article>
          </div>

          <div className="v2-debug-note">
            <p className="v2-debug-note-mark" aria-hidden="true"><Icon name="turn" /></p>
            <div>
              <h3>Bugs keep finding me. I’ve learned to return the favour.</h3>
              <p>
                Years of odd failures and production surprises trained me to look past the obvious symptom, uncover hidden risks, and improve the whole system’s consistency.
              </p>
            </div>
            <a className="v2-button v2-button--yellow" href="mailto:jason.yfyau@gmail.com">
              Email Jason <Icon />
            </a>
          </div>
        </section>

        <section className="v2-contact v2-section" id="contact" aria-labelledby="v2-contact-title">
          <div className="v2-contact-copy">
            <h2 id="v2-contact-title">Got a tricky one?</h2>
            <p>Tell me what you’re working on, what’s getting stuck, and where you’d like a second pair of eyes.</p>
          </div>
          <div className="v2-contact-links">
            <a href="mailto:jason.yfyau@gmail.com"><span>Email</span><strong>jason.yfyau@gmail.com</strong><Icon /></a>
            <a href="https://github.com/yfyau" target="_blank" rel="noopener noreferrer"><span>GitHub</span><strong>github.com/yfyau</strong><Icon /></a>
            <a href="https://www.linkedin.com/in/yfyau/" target="_blank" rel="noopener noreferrer"><span>LinkedIn</span><strong>linkedin.com/in/yfyau</strong><Icon /></a>
          </div>
          <footer className="v2-footer">
            <span>© {displayYear} Jason Yau</span>
            <a href="#top" onClick={() => handleNavClick("top")}>Back to top <Icon name="up" /></a>
          </footer>
        </section>
      </main>
    </div>
  );
}

export default PortfolioV2;
