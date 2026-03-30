import time
import hashlib
import re
from pathlib import Path
from AppControl import d, click, goBack, scroll

visitedHashes = set()
globalClickableElements = set()
Unvisited = set()

def getElementID(el):
    resourceid = el.get("resourceid", "") or ""
    text = el.get("text", "") or ""
    contentdesc = el.get("contentdesc", "") or ""
    classname = el.get("class", "") or ""

    if resourceid:
        return f"rid:{classname}:{resourceid}"
    elif contentdesc:
        return f"desc:{classname}:{contentdesc}"
    elif text:
        return f"text:{classname}:{text}"
    else:
        return None

def getDumpState(retries=3, delay=1.0):
    for _ in range(retries):
        try:
            xml = d.dump_hierarchy()
            if xml and xml.strip():
                return xml
        except Exception:
            pass
        time.sleep(delay)

    raise Exception("Failed to get current XML")


def getHashID(xml):
    normalized = "".join(xml.split())

    # Strip positional/state attributes
    normalized = re.sub(r'bounds="[^"]*"', "", normalized)
    normalized = re.sub(r'focused="[^"]*"', "", normalized)
    normalized = re.sub(r'selected="[^"]*"', "", normalized)
    normalized = re.sub(r'checked="[^"]*"', "", normalized)
    normalized = re.sub(r'scrolled-to="[^"]*"', "", normalized)

    # Strip dynamic text (view counts, timestamps, numbers)
    normalized = re.sub(r'text="[0-9,\.]+[KMB]?\s*(views?|likes?|subscribers?|comments?)?"', 'text=""', normalized)
    normalized = re.sub(r'text="\d+\s*(second|minute|hour|day|week|month|year)s?\s*ago"', 'text=""', normalized)
    normalized = re.sub(r'text="\d[\d,\.]*"', 'text=""', normalized)

    return hashlib.md5(normalized.encode("utf-8")).hexdigest()


def saveXML(hashID, xml, folder="savedxml"):
    Path(folder).mkdir(parents=True, exist_ok=True)
    filePath = Path(folder) / f"{hashID}.xml"
    if not filePath.exists():
        filePath.write_text(xml, encoding="utf-8")


def getClickables():
    elements = []
    seenLocal = set()

    all_nodes = d.xpath('//*[@clickable="true"]').all()

    for el in all_nodes:
        try:
            info = el.info

            item = {
                "resourceid": info.get("resourceName", "") or "",
                "text": info.get("text", "") or "",
                "contentdesc": info.get("contentDescription", "") or "",
                "class": info.get("className", "") or "",
                "bounds": info.get("bounds", None),
            }

            if not item["resourceid"] and not item["text"] and not item["contentdesc"]:
                continue

            key = (
                item["resourceid"],
                item["text"],
                item["contentdesc"],
                item["class"],
            )

            if key in seenLocal:
                continue

            seenLocal.add(key)
            elements.append(item)

        except Exception:
            continue

    return elements


def runDFS():
    xml = getDumpState()
    hashID = getHashID(xml)
    
    if hashID in visitedHashes:
        return
    
    print(f" HashID of the XML {hashID}")
    
    stateCaptureID = hashID
    visitedHashes.add(hashID)
    
    saveXML(hashID, xml)
    
    parsedClickables = getClickables()

    # Only click elements not seen globally
    currentStateClickables = []
    for el in parsedClickables:
        elID = getElementID(el)
        if elID is None:
            continue
        if elID not in globalClickableElements:
            currentStateClickables.append(el)
    print(f" This is the length of the clickables found {len(currentStateClickables)}")
    print(f" clickables found {currentStateClickables}")
    for el in currentStateClickables:
        newStateID = getHashID(getDumpState())
        if newStateID != stateCaptureID:
            globalClickableElements.remove(getElementID(el))
            if stateCaptureID in visitedHashes:
                visitedHashes.remove(stateCaptureID)
            break
        if not click(el):
            print(f" couldn't click {el}")
            continue

        print(f" clicked {el}")
        globalClickableElements.add(getElementID(el))

        afterHash = getHashID(getDumpState())

        if afterHash == hashID:
            print(f" after hash {afterHash} hashID {hashID} both matched")
            continue  # click did nothing, skip
        
        if afterHash in visitedHashes:
            visitedHashes.remove(afterHash)

        print(f" after hash {afterHash} hashID {hashID} didnt match")

        runDFS()
        
        print("going back")
        # Go back to parent screen
        goBack(targetHash=hashID, getStateHash=lambda: getHashID(getDumpState()))

    # Scroll and explore new content
    if scroll():
        afterScrollHash = getHashID(getDumpState())
        if afterScrollHash != hashID:
            runDFS()


def startCrawl():
    runDFS()