"""PrestaShop CMS page payload (Webservice XML for `content_management_system`).

Only the payload is generated. Pushing requires a Webservice key with CMS
permissions: POST <shop>/api/content_management_system with Basic auth
(key as username, empty password). Field names below follow the PrestaShop
1.7/8 CMS resource; confirm against <shop>/api/content_management_system?schema=blank
for your installation (language ids differ per shop)."""
from __future__ import annotations

from xml.sax.saxutils import escape


def cms_payload(title: str, html_or_md: str, slug: str, meta_description: str, active: bool = False,
                lang_id: int = 1, category_id: int = 1) -> str:
    def lang(v):
        return f'<language id="{lang_id}"><![CDATA[{v}]]></language>'
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<prestashop xmlns:xlink="http://www.w3.org/1999/xlink">\n<content>\n'
        f"  <id_cms_category>{category_id}</id_cms_category>\n"
        f"  <active>{1 if active else 0}</active>\n"
        f"  <meta_title>{lang(escape(title))}</meta_title>\n"
        f"  <meta_description>{lang(escape(meta_description))}</meta_description>\n"
        f"  <link_rewrite>{lang(slug)}</link_rewrite>\n"
        f"  <content>{lang(html_or_md)}</content>\n"
        "</content>\n</prestashop>\n"
    )
