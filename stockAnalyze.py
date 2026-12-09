import json
import yfinance as yf
import requests
from datetime import datetime
from bs4 import BeautifulSoup
import warnings
warnings.filterwarnings('ignore')
import analyze

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36'
}

def extractBasicInfo(company, tickerSymbol):
    keysToExtract = ['longName','website','sector','fullTimeEmployees', 'marketCap', 'totalRevenue','epsTrailingTwelveMonths']
    try:
        data = company.info or {}
    except Exception:
        data = {}
    basicInfo = {key: data.get(key, '') for key in keysToExtract}

    if not basicInfo['longName']:
        basicInfo['longName'] = tickerSymbol.upper()
    if not basicInfo['marketCap']:
        try:
            basicInfo['marketCap'] = company.fast_info['market_cap']
        except Exception:
            pass
    if not basicInfo['totalRevenue']:
        try:
            basicInfo['totalRevenue'] = float(company.financials.loc['Total Revenue'].iloc[0])
        except Exception:
            pass
    return basicInfo

def getPriceHistory(company):
    historyDf = company.history(period='1y')
    prices = historyDf['Open'].tolist()
    dates = historyDf.index.strftime('%Y-%m-%d').tolist()
    return {
        'price': prices,
        'date': dates
    }

def getEarningDates(company):
    try:
        earningDatesDf = company.earnings_dates
        allDates = earningDatesDf.index.strftime('%Y-%m-%d').tolist()
    except Exception:
        return []
    date_objects = [datetime.strptime(date, '%Y-%m-%d') for date in allDates]
    currentDate = datetime.now()
    return [date.strftime('%Y-%m-%d') for date in date_objects if date > currentDate]

def getCompanyNews(tickerSymbol):
    try:
        newsList = yf.Search(tickerSymbol, news_count=10).news
    except Exception:
        return []
    allNewsArticles = []
    for newsDict in newsList:
        if 'title' in newsDict and 'link' in newsDict:
            allNewsArticles.append({'title': newsDict['title'], 'link': newsDict['link']})
    return allNewsArticles

def extractnewsArticleTextFromHtml(soup):
    allText = ''
    result = soup.find_all('div', {'class':'body-wrap'})
    for res in result:
        allText += res.text
    return allText

def extractCompanyNewsArticles(newsArticles):
    allArticlesText = ''
    for newsArticle in newsArticles:
        try:
            page = requests.get(newsArticle['link'], headers=headers, timeout=5)
            soup = BeautifulSoup(page.text, 'html.parser')
            if not soup.findAll('a', attrs={'aria-label': 'Continue Reading'}):
                allArticlesText += extractnewsArticleTextFromHtml(soup)
        except Exception:
            continue
    return allArticlesText

def getCompanyStockInfo(tickerSymbol):
    company = yf.Ticker(tickerSymbol)

    priceHistory = getPriceHistory(company)
    if not priceHistory['price']:
        raise NameError("Could not find stock info, ticker may be delisted or does not exist.")

    basicInfo = extractBasicInfo(company, tickerSymbol)
    futureEarningDates = getEarningDates(company)
    newsArticles = getCompanyNews(tickerSymbol)
    newsArticlesAllText = extractCompanyNewsArticles(newsArticles)
    newsTextAnalysis = analyze.analyzeText(newsArticlesAllText) if newsArticlesAllText else None

    return {
        "basicInfo": basicInfo,
        "priceHistory": priceHistory,
        "futureEarningsDates": futureEarningDates,
        "newsArticles": newsArticles,
        "newsTextAnalysis": newsTextAnalysis
    }