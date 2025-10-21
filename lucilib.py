import json
import urllib.parse
from time import sleep

import requests
from bs4 import BeautifulSoup


def search(search_querry, service="tidal", verbose=False):
    verboseprint = print if verbose else lambda *a, **k: None
    search_querry = urllib.parse.quote_plus(search_querry)
    # "http://lucida.to/search?query=bogdan+radczynski&service=tidal&country=US"
    search_url = (
        "http://lucida.to/search?query=" + search_querry + "&service=" + service + "&country=US"
    )
    response = requests.get(search_url, timeout=12)
    soup = BeautifulSoup(response.content, "lxml")
    soup = soup.find("div", id="results").find_all_next("div", class_="metadata")
    type(soup)
    search_result = []
    for entry in soup:
        assert entry is not None
        title = entry.find("h1").get_text(strip=True)
        author = entry.find("h2").get_text(strip=True)
        url = entry.find("a")["href"]
        url = urllib.parse.unquote(url[6:])
        search_result.append((title, author, url))

    return search_result

def download_track(track_url, service="tidal", buffer_size=8192, stream=False, verbose=False):
    verboseprint = print if verbose else lambda *a, **k: None
    verboseprint("#first stage")
    postobj = {
        "url": track_url,
        "metadata": True,
        "compat": False,
        "private": False,
        "handoff": True,
        "account": {"type": "country", "id": "auto"},
        "upload": {"enabled": False, "service": "pixeldrain"},
        "downscale": "original",
        "token": {
            "primary": "9jAWgjyVaH0_tC0m6LNzg2OPQD8",
            "secondary": "eXCBNKFMM4fDDuM0mVXOTlWgl54",
            "expiry": 1760998972,
        },
    }

    response = requests.post(
        "https://lucida.to/api/load?url=%2Fapi%2Ffetch%2Fstream%2Fv2", json=postobj
    )

    rejson = json.loads(response.text)
    verboseprint(rejson)
    if rejson["success"] == False:
        raise RuntimeError(rejson["error"])
    verboseprint()

    verboseprint("#second stage")
    sec_stage_url = (
        "https://lucida.to/api/load?url=%2Fapi%2Ffetch%2Frequest%2F"
        + rejson["handoff"]
        + "&force="
        + rejson["server"]
    )
    verboseprint(sec_stage_url)

    sec_stage_req = requests.get(sec_stage_url)
    verboseprint(sec_stage_req.text)
    verboseprint(sec_stage_req.headers)

    verboseprint("loop:")
    while sec_stage_req.text != '{"success":true,"status":"completed","message":"Rip completed"}':
        if sec_stage_req.text == '{"success":false,"error":"Request not found."}':
            raise RuntimeError("server error")
        sec_stage_req = requests.get(sec_stage_url)
        verboseprint(sec_stage_req.text)
        sleep(5)
    verboseprint()

    verboseprint("#third stage")
    trd_stage_url = (
        "https://lucida.to/api/load?url=%2Fapi%2Ffetch%2Frequest%2F"
        + rejson["handoff"]
        + "%2Fdownload"
        + "&force="
        + rejson["server"]
    )
    verboseprint(trd_stage_url)

    with requests.get(trd_stage_url, allow_redirects=True, stream=True) as trd_stage_req:
        # verboseprint(trd_stage_req.text)
        filename = urllib.parse.unquote(trd_stage_req.headers["content-disposition"].split("'")[2])
        verboseprint("filename:", filename)
        if stream:
            for chunk in trd_stage_req.iter_content(chunk_size=buffer_size):
                print(chunk)
        else:
            with open(filename, "wb") as f:
                for chunk in trd_stage_req.iter_content(chunk_size=buffer_size):
                    f.write(chunk)

        verboseprint("download ended")

def download_album(album_url, verbose=False):
    verboseprint = print if verbose else lambda *a, **k: None

# only for testing
if __name__ == "__main__":
    # splited = urllib.parse.urlsplit(
    #     "http://lucida.to/search?query=bogdan+radczynski&service=tidal&country=US"
    # )
    # print(search("queen bohemian rapsody"))
    download_track("http://www.tidal.com/track/5527353")
    # download_track("https://tidal.com/track/363232310")
    # download_track("https://tidal.com/track/")

    # SplitResult(scheme='https', netloc='lucida.to', path='/search', query='query=bogdan+radczynski&service=tidal&country=US', fragment='')
    # print(splited)
