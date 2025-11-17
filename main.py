# -*- coding: utf-8 -*-

import os
from datetime import datetime, timedelta
from utils import news_crawler
from utils import preprocessing

project_path = os.path.dirname(os.path.realpath(__file__))  # 获取项目路径
news_path = os.path.join(project_path, 'news')  # 新闻数据存放目录路径
if not os.path.exists(news_path):  # 创建news文件夹
    os.mkdir(news_path)

end_time = datetime.now()
start_time = end_time - timedelta(days=30)
time_fmt = '%Y-%m-%d %H:%M'

xinhuanet_news_df = news_crawler.get_latest_news(
    'xinhuanet',
    top=100,
    show_content=True,
    start_time=end_time.strftime(time_fmt),
    min_time=start_time.strftime(time_fmt)
)

news_crawler.save_news(xinhuanet_news_df, os.path.join(news_path, 'xinhuanet_full_history.csv'))

news_df = preprocessing.data_filter(xinhuanet_news_df)
news_df['content'] = news_df['content'].map(lambda x: preprocessing.clean_content(x))

news_crawler.save_news(news_df, os.path.join(news_path, 'xinhuanet_filtered_history.csv'))
