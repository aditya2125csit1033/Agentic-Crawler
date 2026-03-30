from AppControl import openApp
from Crawler import startCrawl
import time 

if __name__ == "__main__":
    openApp()
    time.sleep(5)
    startCrawl()