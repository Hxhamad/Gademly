"""
Playwright Stealth Worker for AeroApply.
Implements anti-detection measures for LinkedIn and other job platforms.
"""

import asyncio
import random
import time
from typing import Optional
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Route, Request, Response
from playwright._impl._api_types import TimeoutError as PlaywrightTimeout


@dataclass
class StealthConfig:
    """Configuration for stealth browser automation."""
    headless: bool = True
    browser_type: str = "chromium"
    viewport_width: int = 1920
    viewport_height: int = 1080
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
    locale: str = "en-US,en;q=0.9"
    timezone_id: str = "America/New_York"
    geolocation: dict = field(default_factory=lambda: {"latitude": 40.7128, "longitude": -74.0060})
    permissions: list = ["geolocation"]

    # Anti-detection
    webgl_vendor: str = "Intel Inc."
    webgl_renderer: str = "Intel Iris OpenGL Engine"
    navigator_platform: str = "Win32"
    device_memory: int = 8
    hardware_concurrency: int = 8


class StealthBrowser:
    """
    Playwright-based stealth browser with anti-detection measures.
    """

    def __init__(self, config: StealthConfig | None = None):
        self.config = config or StealthConfig()
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._contexts: dict[str, BrowserContext] = {}

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def start(self):
        """Initialize Playwright and launch browser."""
        self._playwright = await async_playwright().start()

        # Apply stealth patches
        self._apply_stealth_patches()

        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-accelerated-2d-canvas",
            "--no-first-run",
            "--no-zygote",
            "--disable-gpu",
            "--window-size=1920,1080",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
        ]

        self._browser = await getattr(self._playwright, self.config.browser_type).launch(
            headless=self.config.headless,
            args=browser_args,
        )

    def _apply_stealth_patches(self):
        """Apply stealth patches to prevent detection."""

        # Patch to remove webdriver property
        original_route = Route

        async def stealth_route(route: Route, request: Request):
            if request.url.startswith("data:"):
                await route.continue_()
                return

            # Add custom headers
            headers = {
                **request.headers,
                "Accept-Language": self.config.locale,
                "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "Upgrade-Insecure-Requests": "1",
            }

            await route.continue_(headers=headers)

        # Override Route handler for stealth
        Route.handle = lambda r, req: stealth_route(r, req)

    async def create_context(self, context_id: str) -> BrowserContext:
        """Create a new stealth browser context."""
        context = await self._browser.new_context(
            viewport={"width": self.config.viewport_width, "height": self.config.viewport_height},
            user_agent=self.config.user_agent,
            locale=self.config.locale,
            timezone_id=self.config.timezone_id,
            geolocation=self.config.geolocation,
            permissions=self.config.permissions,
            ignore_https_errors=True,
        )

        # Apply stealth script to context
        await context.add_init_script(self._get_stealth_script())

        self._contexts[context_id] = context
        return context

    async def close_context(self, context_id: str):
        """Close a specific browser context."""
        if context_id in self._contexts:
            await self._contexts[context_id].close()
            del self._contexts[context_id]

    async def close(self):
        """Close browser and cleanup."""
        for context in list(self._contexts.values()):
            await context.close()
        self._contexts.clear()

        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    def _get_stealth_script(self) -> str:
        """Generate JavaScript to inject for stealth."""
        return f"""
        // Remove webdriver property
        Object.defineProperty(navigator, 'webdriver', {{
            get: () => undefined,
            configurable: true
        }});

        // Mock plugins
        Object.defineProperty(navigator, 'plugins', {{
            get: () => [
                {{
                    name: 'Chrome PDF Plugin',
                    description: 'Portable Document Format',
                    filename: 'internal-pdf-viewer'
                }},
                {{
                    name: 'Chrome PDF Viewer',
                    description: '',
                    filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'
                }},
                {{
                    name: 'Native Client',
                    description: '',
                    filename: 'internal-nacl-plugin'
                }}
            ],
            configurable: true
        }});

        // Mock languages
        Object.defineProperty(navigator, 'languages', {{
            get: () => ['{self.config.locale}'],
            configurable: true
        }});

        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({{ state: Notification.permission }}) :
                originalQuery(parameters)
        );

        // WebGL spoofing
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {{
            if (parameter === 37445) {{
                return '{self.config.webgl_vendor}';
            }}
            if (parameter === 37446) {{
                return '{self.config.webgl_renderer}';
            }}
            return getParameter.apply(this, arguments);
        }};

        // Device memory
        Object.defineProperty(navigator, 'deviceMemory', {{
            get: () => {self.config.device_memory},
            configurable: true
        }});

        // Hardware concurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {{
            get: () => {self.config.hardware_concurrency},
            configurable: true
        }});

        // Platform
        Object.defineProperty(navigator, 'platform', {{
            get: () => '{self.config.navigator_platform}',
            configurable: true
        }});

        // Chrome runtime
        window.chrome = {{
            runtime: {{}},
            loadTimes: () => {{}},
            csi: () => {{}}
        }};
        """

    @staticmethod
    async def human_delay(min_ms: int = 500, max_ms: int = 4000):
        """Random delay to mimic human behavior."""
        delay = random.uniform(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)


class HumanMouse:
    """
    Human-like mouse movement using Bezier curves.
    """

    def __init__(self, page: Page):
        self.page = page

    async def move_to(self, x: int, y: int, human: bool = True):
        """Move mouse to target position with human-like trajectory."""
        if not human:
            await self.page.mouse.move(x, y)
            return

        # Get current mouse position (default to top-left)
        current_x, current_y = 0, 0

        # Generate control points for Bezier curve
        distance = ((x - current_x) ** 2 + (y - current_y) ** 2) ** 0.5
        num_points = max(int(distance / 50), 5)

        # Create natural-looking curve with variance
        points = [(current_x, current_y)]
        for i in range(1, num_points + 1):
            t = i / num_points
            # Add curve with slight overshoot
            curve = t + (random.uniform(-0.1, 0.1) * (1 - abs(t - 0.5) * 2))
            curve = max(0, min(1, curve))

            px = current_x + (x - current_x) * curve + random.uniform(-20, 20)
            py = current_y + (y - current_y) * curve + random.uniform(-20, 20)
            points.append((int(px), int(py)))

        # Execute movement with pauses
        for px, py in points:
            await self.page.mouse.move(px, py)
            await asyncio.sleep(random.uniform(0.01, 0.03))

    async def click(
        self,
        x: int,
        y: int,
        delay_before: tuple[int, int] = (100, 500),
        delay_after: tuple[int, int] = (50, 200),
    ):
        """Click with human-like timing."""
        await self.human_idle(delay_before[0], delay_before[1])
        await self.page.mouse.click(x, y)
        await self.human_idle(delay_after[0], delay_after[1])

    async def type_text(self, text: str, delay_range: tuple[float, float] = (0.05, 0.15)):
        """Type text with variable delay between characters."""
        for char in text:
            await self.page.keyboard.type(char)
            await asyncio.sleep(random.uniform(*delay_range))

    @staticmethod
    async def human_idle(min_ms: int = 500, max_ms: int = 4000):
        """Random idle time."""
        delay = random.uniform(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)


async def safe_click(
    page: Page,
    selector: str,
    timeout: float = 5000,
    retries: int = 3,
    human: bool = True,
):
    """
    Safely click an element with retry logic and human-like behavior.
    """
    mouse = HumanMouse(page)

    for attempt in range(retries):
        try:
            # Wait for element
            element = await page.wait_for_selector(selector, timeout=timeout)

            # Scroll into view
            await element.scroll_into_view_if_needed()

            # Human-like delay before action
            if human:
                await HumanMouse.human_idle(200, 1000)

            # Get element bounds
            box = await element.bounding_box()
            if box:
                # Click center of element
                x = box.x + box.width / 2
                y = box.y + box.height / 2
                await mouse.click(int(x), int(y))
                return True

        except PlaywrightTimeout:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(1)

        except Exception:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(1)

    return False
