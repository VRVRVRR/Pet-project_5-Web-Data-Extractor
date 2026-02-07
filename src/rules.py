from dataclasses import dataclass


@dataclass
class Rule:
    tag: str               # exp. "h3", "div", "p"
    attr_name: str         # exp. "class", "id"
    attr_value: str        # exp. "title", "name"
    column_name: str       # column name for sherching result

    def as_bs4_kwargs(self):
        """
        Prepares arguments for BeautifulSoup: name and attrs.
        """
        name = (self.tag or "").strip() or True
        attrs = {}
        if self.attr_name and self.attr_value:
            attrs[self.attr_name.strip()] = self.attr_value.strip()
        return name, attrs
