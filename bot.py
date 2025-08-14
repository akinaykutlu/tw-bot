import tweepy
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
ACCESS_TOKEN_SECRET = os.getenv("ACCESS_TOKEN_SECRET")

auth = tweepy.OAuthHandler(API_KEY, API_SECRET)
auth.set_access_token(ACCESS_TOKEN, ACCESS_TOKEN_SECRET)
api = tweepy.API(auth)

def load_accounts(filename="accounts.txt"):
    with open(filename, "r") as f:
        return [line.strip() for line in f if line.strip()]

def load_hashtags(filename="hashtags.txt"):
    hashtag_map = {}
    with open(filename, "r") as f:
        for line in f:
            if ":" in line:
                user, tags = line.strip().split(":", 1)
                hashtag_map[user.strip()] = tags.strip()
    return hashtag_map

def get_video_url(tweet):
    variants = tweet._json["extended_entities"]["media"][0]["video_info"]["variants"]
    for v in variants:
        if v.get("content_type") == "video/mp4":
            return v["url"]
    return None

def download_video(url, filename="video.mp4"):
    r = requests.get(url, stream=True)
    with open(filename, "wb") as f:
        for chunk in r.iter_content(chunk_size=1024):
            if chunk:
                f.write(chunk)
    return filename

def rewrite_text(original, source_user, hashtags):
    base = original.split("http")[0].strip()
    new_text = f"{base}\n\nKaynak: @{source_user} 🔁\n{hashtags}"
    return new_text[:280]

def get_latest_video_tweet(user):
    tweets = api.user_timeline(screen_name=user, count=10, tweet_mode="extended")
    for tweet in tweets:
        if "extended_entities" in tweet._json:
            media = tweet._json["extended_entities"]["media"]
            if media[0]["type"] == "video":
                video_url = get_video_url(tweet)
                return tweet.full_text, video_url
    return None, None

accounts = load_accounts()
hashtag_map = load_hashtags()

for user in accounts:
    text, video_url = get_latest_video_tweet(user)
    if video_url:
        video_path = download_video(video_url)
        hashtags = hashtag_map.get(user, "#viral")  # varsayılan hashtag
        rewritten = rewrite_text(text, user, hashtags)
        media = api.media_upload(video_path)
        api.update_status(status=rewritten, media_ids=[media.media_id])
        print("Tweet gönderildi:", rewritten)
        os.remove(video_path)
        break
