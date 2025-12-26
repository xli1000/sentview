import sys
import os
import logging
import time
from dateutil import parser
from twitter import Api

sys.path.insert(0, os.path.abspath('..'))

from sentview.shared import dbsession
from sentview.tweet.models import Tweet
from sentview.config import config
import requests

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

api = Api(
	config.TWITTER_CONSUMER_KEY,
	config.TWITTER_CONSUMER_SECRET,
	config.TWITTER_ACCESS_TOKEN_KEY,
	config.TWITTER_ACCESS_TOKEN_SECRET
)

def process_tweet(raw_tweet):
	if 'text' in raw_tweet:
		try:
			tw = Tweet(
				text=raw_tweet['text'],
				lang=raw_tweet.get('lang')
			)
			tw.ts = parser.parse(raw_tweet['created_at'])
			if raw_tweet.get('user'):
				tw.username = raw_tweet['user'].get('screen_name')
				if raw_tweet['user'].get('location'):
					tw.loc = raw_tweet['user']['location'][0:63]
			if raw_tweet.get('geo') and raw_tweet['geo'].get('coordinates'):
				tw.lat = raw_tweet['geo']['coordinates'][0]
				tw.lng = raw_tweet['geo']['coordinates'][1]
			if raw_tweet.get('retweeted_status'):
				tw.retweet = True
			else:
				tw.retweet = False

			dbsession.add(tw)
			dbsession.commit()
		except Exception as e:
			logger.error(f"Error processing tweet: {e}", exc_info=True)
			dbsession.rollback()
			raise

def main():
	retry_delay = 1
	max_retry_delay = 300
	consecutive_errors = 0

	logger.info("Starting tweet collection...")

	while True:
		try:
			logger.info("Connecting to Twitter stream...")
			for raw_tweet in api.GetStreamSample():
				try:
					process_tweet(raw_tweet)
					retry_delay = 1
					consecutive_errors = 0
				except Exception as e:
					logger.error(f"Failed to process individual tweet: {e}")
					consecutive_errors += 1
					if consecutive_errors > 100:
						logger.critical(f"Too many consecutive errors ({consecutive_errors}), backing off...")
						time.sleep(retry_delay)
						retry_delay = min(retry_delay * 2, max_retry_delay)
						consecutive_errors = 0

		except requests.exceptions.ChunkedEncodingError as e:
			logger.warning(f"ChunkedEncodingError: {e}. Retrying in {retry_delay}s...")
			time.sleep(retry_delay)
			retry_delay = min(retry_delay * 2, max_retry_delay)
		except requests.exceptions.RequestException as e:
			logger.error(f"Request error: {e}. Retrying in {retry_delay}s...")
			time.sleep(retry_delay)
			retry_delay = min(retry_delay * 2, max_retry_delay)
		except KeyboardInterrupt:
			logger.info("Shutting down gracefully...")
			break
		except Exception as e:
			logger.exception(f"Unexpected error: {e}. Retrying in {retry_delay}s...")
			time.sleep(retry_delay)
			retry_delay = min(retry_delay * 2, max_retry_delay)



if __name__ == '__main__':
	main()
