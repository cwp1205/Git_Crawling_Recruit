import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

def crawl_jobkorea():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    url = "https://www.jobkorea.co.kr/Search/?stext=데이터분석&Page_No=1"
    driver.get(url)
    time.sleep(4)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    driver.quit()

    cards = soup.find_all(attrs={"data-sentry-component": "CardJob"})

    # ✅ 상단 5개 제외
    cards = cards[5:]

    data = []
    for card in cards:
        # 공고 제목 + 링크
        title_span = card.find("span", class_=lambda c: c and "size18" in c)
        recruit = title_span.get_text(strip=True) if title_span else ""

        title_link = title_span.find_parent("a") if title_span else None
        link = ""
        if title_link and title_link.get("href"):
            href = title_link["href"]
            link = href if href.startswith("http") else "https://www.jobkorea.co.kr" + href

        # 회사명
        company_span = card.find("span", class_=lambda c: c and "size16" in c)
        company = company_span.get_text(strip=True) if company_span else ""

        # 지역 + 직무
        gray_chips = card.find_all(attrs={"data-sentry-component": "GrayChip"})
        location, job_type = "", ""
        if len(gray_chips) >= 1:
            loc_span = gray_chips[0].find("span", class_=lambda c: c and "size14" in c)
            location = loc_span.get_text(strip=True) if loc_span else ""
        if len(gray_chips) >= 2:
            job_span = gray_chips[1].find("span", class_=lambda c: c and "size14" in c)
            job_type = job_span.get_text(strip=True) if job_span else ""

        # 경력 + 마감일
        size13_spans = card.find_all("span", class_=lambda c: c and "size13" in c)
        career, deadline = "", ""
        for span in size13_spans:
            text = span.get_text(strip=True)
            if any(k in text for k in ["경력", "신입", "경력무관"]) and len(text) < 15:
                career = text
            if any(k in text for k in ["마감", "상시채용", "내일마감", "오늘마감"]):
                deadline = text

        detail = f"{location} | {job_type} | {career} | {deadline}"

        if recruit:
            data.append({
                "Site": "Job_Korea",
                "Col_Company": company,
                "Col_Recruit": recruit,
                "Col_detail": detail,
                "Col_url": link
            })

    df = pd.DataFrame(data)
    return df

def crawl_saramin():
    options = Options()
    # options.add_argument("--headless")  # 일단 주석처리: 브라우저 직접 눈으로 보면서 확인
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    
    url = "https://www.saramin.co.kr/zf_user/search/recruit?searchType=search&searchword=데이터분석&recruitPage=1"
    driver.get(url)
    time.sleep(3)  # 페이지 완전히 로딩될 때까지 대기
    
    soup = BeautifulSoup(driver.page_source, "html.parser")
    driver.quit()
    
    jobs = soup.select(".item_recruit")

    data = []
    for job in jobs:
        try: company = job.select_one(".corp_name a").text.strip()
        except: company = ""
        try: recruit = job.select_one(".job_tit a").text.strip()
        except: recruit = ""
        try: detail = job.select_one(".job_condition").text.strip().replace("\n", " ")
        except: detail = ""
        try: link = "https://www.saramin.co.kr" + job.select_one(".job_tit a")["href"]
        except: link = ""
        
        data.append({
            "Site": "Saramin",
            "Col_Company": company,
            "Col_Recruit": recruit,
            "Col_detail": detail,
            "Col_url": link
        })
    
    return pd.DataFrame(data)


st.title("Title")

if st.button("Recruit Searching"):

    df_job = crawl_jobkorea()
    df_sar = crawl_saramin()

    # 전체 데이터 합치기
    df_all = pd.concat([df_job, df_sar], ignore_index=True)

    # ① 전체 채용공고 데이터프레임 표시
    st.dataframe(df_all)

    # ② 사이트별 수집 건수 요약 표
    summary = df_all.groupby("Site").size().reset_index(name="Count")
    summary["Ratio"] = (summary["Count"] / summary["Count"].sum() * 100).round(2)
    st.dataframe(summary, use_container_width=False)

    # ③ 파이 차트 (Plotly)
    st.subheader("Recruitment Ratio")
    fig = px.pie(
        summary,
        values="Count",
        names="Site",
        color_discrete_sequence=["#4C72B0", "#87CEEB"]
    )
    st.plotly_chart(fig)
