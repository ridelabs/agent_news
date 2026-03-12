from fastapi import APIRouter, Depends
from app.schemas import CrawlNewsRequest, CrawlNewsResponse
from app.services.crawl_service import crawl_news_agent


router = APIRouter(prefix="/crawlers", tags=["crawlers"])

@router.post("/news", response_model=list[CrawlNewsResponse])
def generate_news_search(request: CrawlNewsRequest):
    return crawl_news_agent(request)


