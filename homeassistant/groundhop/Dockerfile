# GroundHop draait in gewone Python; het werk staat in run.sh.
FROM python:3.12-slim

# git voor het bijwerken, tzdata zodat 00:00 jouw middernacht is (Home Assistant
# geeft de tijdzone mee in TZ).
RUN apt-get update \
 && apt-get install -y --no-install-recommends git tzdata ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Dezelfde onderdelen als requirements.txt in de hoofdmap (test/homeassistant.test.py
# bewaakt dat). Komt er later iets bij, dan installeert opstarten.py het zelf.
RUN pip install --no-cache-dir \
      "requests>=2.31.0" "rich>=13.7.0" "curl_cffi>=0.6.0" \
      "beautifulsoup4>=4.12.0" "lxml>=5.0.0"

COPY run.sh /run.sh
RUN chmod +x /run.sh
CMD ["/run.sh"]
