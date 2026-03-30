from Config import PACKAGE, CRAWLERCONFIG
import uiautomator2 as u2
d = u2.connect()
import time
import re 

def openApp():
    d.app_start(PACKAGE)

def _get_center_from_bounds(bounds):
    if not bounds:
        return None

    if isinstance(bounds, dict):
        left = bounds.get("left")
        top = bounds.get("top")
        right = bounds.get("right")
        bottom = bounds.get("bottom")
        if None not in (left, top, right, bottom):
            return (left + right) // 2, (top + bottom) // 2

    if isinstance(bounds, (list, tuple)) and len(bounds) == 4:
        left, top, right, bottom = bounds
        return (left + right) // 2, (top + bottom) // 2

    if isinstance(bounds, str):
        nums = list(map(int, re.findall(r"\d+", bounds)))
        if len(nums) == 4:
            x1, y1, x2, y2 = nums
            return (x1 + x2) // 2, (y1 + y2) // 2

    return None

def click(el):
    try:
        bounds = el.get("bounds", None)
        resourceid = el.get("resourceid", "") or ""
        contentdesc = el.get("contentdesc", "") or ""
        text = el.get("text", "") or ""

        # 1. Bounds — most precise
        center = _get_center_from_bounds(bounds)
        if center:
            x, y = center
            d.click(x, y)
            time.sleep(CRAWLERCONFIG["postActionDelay"])
            return True

        # 2. Resource ID
        if resourceid and d(resourceId=resourceid).exists:
            d(resourceId=resourceid).click()
            time.sleep(CRAWLERCONFIG["postActionDelay"])
            return True

        # 3. Content Description
        if contentdesc and d(description=contentdesc).exists:
            d(description=contentdesc).click()
            time.sleep(CRAWLERCONFIG["postActionDelay"])
            return True

        # 4. Text — last resort
        if text and d(text=text).exists:
            d(text=text).click()
            time.sleep(CRAWLERCONFIG["postActionDelay"])
            return True

        return False
    except Exception:
        return False

def goBack(targetHash=None, getStateHash=None):
    try:
        if targetHash is not None and getStateHash is not None:
            if getStateHash() == targetHash:
                return True  # already at target, don't press back

        d.press("back")
        time.sleep(CRAWLERCONFIG["postActionDelay"])

        if targetHash is not None and getStateHash is not None:
            return getStateHash() == targetHash

        return True
    except Exception:
        return False
 
def scroll(maxRetries=3):
    """
    Scroll up (swipe up) to reveal more content.
    Retries up to maxRetries times if swipe fails.
    Returns True if swipe succeeded, False otherwise.
    """
    try:
        for _ in range(maxRetries):
            try:
                d.swipe_ext("up", scale=CRAWLERCONFIG["smallScrollScale"])
                time.sleep(CRAWLERCONFIG["postActionDelay"])
                return True
            except Exception:
                time.sleep(0.5)
 
        return False
    except Exception:
        return False