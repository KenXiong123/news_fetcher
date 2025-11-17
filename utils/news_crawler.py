# -*- coding:utf-8 -*-

import urllib.request
import json
import re
from html.parser import HTMLParser
from random import randint
from datetime import datetime
import pandas as pd

LATEST_COLS = ['title', 'time', 'url']
LATEST_COLS_C = ['title', 'time', 'url', 'content']

sina_template_url = 'http://roll.news.sina.com.cn/interface/rollnews_ch_out_interface.php' \
                    '?col=43&spec=&type=&ch=03&k=&offset_page=0&offset_num=0&num={}&asc=&page=1&r=0.{}'
sohu_template_url = 'http://v2.sohu.com/public-api/feed?scene=CHANNEL&sceneId=15&page=1&size={}'
xinhuanet_template_url = 'http://qc.wa.news.cn/nodeart/list?nid=11147664&pgnum={}&cnt={}&tp=1&orderby=1'
nets = ['sina', 'sohu', 'xinhuanet']

template_urls = {
    'sina': sina_template_url,
    'sohu': sohu_template_url,
    'xinhuanet': xinhuanet_template_url
}
most_top = {
    'sina': 6000,
    'sohu': 1000,
    'xinhuanet': 1000
}
latest_news_functions = {
    'sina': 'get_sina_latest_news',
    'sohu': 'get_sohu_latest_news',
    'xinhuanet': 'get_xinhuanet_latest_news'
}
container_ids = {
    'sina': ['artibody'],
    'sohu': ['mp-editor'],
    'xinhuanet': ['p-detail']
}


class ParagraphExtractor(HTMLParser):
    """Extract text from paragraph tags under specific container ids."""

    def __init__(self, target_ids):
        super().__init__()
        self.target_ids = set(target_ids)
        self.stack = []
        self.current_paragraph = None
        self.paragraphs = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if attrs_dict.get('id') in self.target_ids:
            self.stack.append(True)
        elif self.stack and self.stack[-1]:
            self.stack.append(True)
        else:
            self.stack.append(False)
        if tag == 'p' and self.stack and self.stack[-1]:
            self.current_paragraph = []

    def handle_data(self, data):
        if self.current_paragraph is not None:
            self.current_paragraph.append(data)

    def handle_endtag(self, tag):
        if tag == 'p' and self.current_paragraph is not None:
            text = ''.join(self.current_paragraph).strip()
            if text:
                self.paragraphs.append(text)
            self.current_paragraph = None
        if self.stack:
            self.stack.pop()


def get_latest_news(net, top=80, show_content=False, **kwargs):
    """
    获取即时财经新闻（新浪、搜狐、新华网）
    :param net: string，指定网站名
    :param top: 数值，显示最新消息的条数，默认为80条；在None的情况下表示不限条数
    :param show_content: 是否显示新闻内容，默认False
    :param kwargs: 传递给具体站点抓取函数的额外参数
    :return: DataFrame
        title: 新闻标题
        time: 发布时间
        url: 新闻链接
        content: 新闻内容（在show_content为True的情况下出现）
    """
    assert net in nets, '参数1(net)错误！应为' + '、'.join(nets) + '中的一个！'
    most_top_num = most_top[net]
    if top is not None and top > most_top_num:
        print('top>{}，将获取{}条即时财经新闻'.format(most_top_num, most_top_num))
        top = most_top_num
    latest_news_function = latest_news_functions[net]
    template_url = template_urls[net]
    func = globals()[latest_news_function]
    df = func(template_url, top, show_content, **kwargs)
    return df


def latest_content(net, url):
    """
    获取即时财经新闻内容
    :param net: 指定网站名
    :param url: 新闻链接
    :return: string
        返回新闻的文字内容
    """
    content = ''
    try:
        request = urllib.request.Request(url)
        with urllib.request.urlopen(request, timeout=10) as response:
            encoding = response.headers.get_content_charset('utf-8')
            html = response.read().decode(encoding, errors='ignore')
        parser = ParagraphExtractor(container_ids.get(net, []))
        parser.feed(html)
        if parser.paragraphs:
            content = '\n'.join(parser.paragraphs)
        else:
            content = re.sub(r'<[^>]+>', '', html)
        content = re.sub(r'(\r*\n)+', '\n', content)
    except Exception as e:
        print(e)
    return content


def get_sina_latest_news(template_url, top=80, show_content=False):
    """获取新浪即时财经新闻"""
    try:
        url = template_url.format(top, randint(10 ** 15, (10 ** 16) - 1))
        request = urllib.request.Request(url)
        data_str = urllib.request.urlopen(request, timeout=10).read()
        data_str = data_str.decode('gbk')
        data_str = data_str.split('=')[1][:-1]
        data_str = eval(data_str, type('Dummy', (dict,), dict(__getitem__=lambda s, n: n))())
        data_str = json.dumps(data_str)
        data_str = json.loads(data_str)
        data_str = data_str['list']
        data = []
        for r in data_str:
            rt = datetime.fromtimestamp(r['time'])
            rt_str = datetime.strftime(rt, '%Y-%m-%d %H:%M')
            row = [r['title'], rt_str, r['url']]
            if show_content:
                print('downloading %s' % r['url'])
                row.append(latest_content('sina', r['url']))
            data.append(row)
        df = pd.DataFrame(data, columns=LATEST_COLS_C if show_content else LATEST_COLS)
        return df
    except Exception as e:
        print(e)


def get_sohu_latest_news(template_url, top=80, show_content=False):
    """获取搜狐即时财经新闻"""
    try:
        url = template_url.format(top)
        request = urllib.request.Request(url)
        data_str = urllib.request.urlopen(request, timeout=10).read()
        data_str = data_str.decode('utf-8')
        data_str = data_str[1:-1]
        data_str = eval(data_str, type('Dummy', (dict,), dict(__getitem__=lambda s, n: n))())
        data_str = json.dumps(data_str)
        data_str = json.loads(data_str)
        data = []
        for r in data_str:
            rt = datetime.fromtimestamp(r['publicTime'] // 1000)
            rt_str = datetime.strftime(rt, '%Y-%m-%d %H:%M')
            r_url = 'http://www.sohu.com/a/' + str(r['id']) + '_' + str(r['authorId'])
            row = [r['title'], rt_str, r_url]
            if show_content:
                print('downloading %s' % r_url)
                row.append(latest_content('sohu', r_url))
            data.append(row)
        df = pd.DataFrame(data, columns=LATEST_COLS_C if show_content else LATEST_COLS)
        return df
    except Exception as e:
        print(e)


def get_xinhuanet_latest_news(template_url, top=80, show_content=False, start_time=None, min_time=None):
    """
    获取新华网即时财经新闻
    :param start_time: string，格式为'%Y-%m-%d %H:%M'，用于指定结束时间；传入后将跳过晚于该时间的新闻
    :param min_time: string，格式为'%Y-%m-%d %H:%M'，用于指定起始时间；传入后将跳过早于该时间的新闻
    """
    try:
        last_allowed_time = None
        if start_time:
            last_allowed_time = datetime.strptime(start_time, '%Y-%m-%d %H:%M')
        earliest_allowed_time = None
        if min_time:
            earliest_allowed_time = datetime.strptime(min_time, '%Y-%m-%d %H:%M')
        remaining = top
        pgnum = 1
        data = []
        reached_earliest = False
        while True:
            if remaining == 0:
                break
            cnt = 200 if remaining is None else min(remaining, 200)
            url = template_url.format(pgnum, cnt)
            pgnum += 1
            request = urllib.request.Request(url)
            data_str = urllib.request.urlopen(request, timeout=10).read()
            data_str = data_str.decode('utf-8')
            data_str = data_str[1:-1]
            data_str = eval(data_str, type('Dummy', (dict,), dict(__getitem__=lambda s, n: n))())
            data_str = json.dumps(data_str)
            data_str = json.loads(data_str)
            data_str = data_str['data']['list']
            if not data_str:
                break
            for r in data_str:
                rt = datetime.strptime(r['PubTime'], '%Y-%m-%d %H:%M:%S')
                rt_str = datetime.strftime(rt, '%Y-%m-%d %H:%M')
                if last_allowed_time and rt > last_allowed_time:
                    continue
                if earliest_allowed_time and rt < earliest_allowed_time:
                    reached_earliest = True
                    break
                row = [r['Title'], rt_str, r['LinkUrl']]
                if show_content:
                    print('downloading %s' % r['LinkUrl'])
                    row.append(latest_content('xinhuanet', r['LinkUrl']))
                data.append(row)
                if remaining is not None:
                    remaining -= 1
                    if remaining == 0:
                        break
            if reached_earliest:
                break
            if remaining is not None and remaining == 0:
                break
        df = pd.DataFrame(data, columns=LATEST_COLS_C if show_content else LATEST_COLS)
        return df
    except Exception as e:
        print(e)


def save_news(news_df, path):
    """保存新闻"""
    news_df.to_csv(path, index=False, encoding='gb18030')
    # news_df.to_csv(path, index=False)


def replace_line_terminator(x):
    """替换行终止符"""
    try:
        x = re.sub(r'\r\n', '\n', x)
    except TypeError:
        pass
    return x


def load_news(path):
    """加载新闻"""
    news_df = pd.read_csv(path, encoding='gb18030')
    news_df = news_df.applymap(replace_line_terminator)
    return news_df
