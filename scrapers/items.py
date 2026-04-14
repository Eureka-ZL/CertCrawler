import scrapy


class NewsItem(scrapy.Item):
    title = scrapy.Field()
    url = scrapy.Field()
    publish_date = scrapy.Field()
    source = scrapy.Field()
    crawled_at = scrapy.Field()
    description = scrapy.Field()
    content = scrapy.Field()
    summary = scrapy.Field()

    # Extended Fields (Req Doc)
    device_class = scrapy.Field()  # Medical Device Class (I, II, III)
    recall_reason = scrapy.Field()  # Reason for Recall/Event
    goods_description = scrapy.Field()  # Customs Goods Description
    ruling_description = scrapy.Field()  # Customs Ruling Description
