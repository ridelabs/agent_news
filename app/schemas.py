from pydantic import BaseModel

class CrawlNewsRequest(BaseModel):
    to_find: str

class CrawlNewsResponse(BaseModel):
    url: str
    summary: str
    reasoning: str

