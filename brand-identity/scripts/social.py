"""The post kit: the few kinds of post a small brand really publishes, at 4:5. build_templates.py draws them and
build_guide.py shows those same files, so this list is the only thing the two share."""
# (file name, string key of its caption), in the order the guide shows them: single posts, then the carousel
POSTS = [('post-announcement', 'kit_announcement'), ('post-quote', 'kit_quote'), ('post-event', 'kit_event'),
         ('post-photo', 'kit_photo')]
CAROUSEL = [('carousel-1', 'kit_cover'), ('carousel-2', 'kit_point'), ('carousel-3', 'kit_close')]
W, H = 1080, 1350
