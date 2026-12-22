"""Give the sales list filters to a site that installed the app before them, only where the site has no setting of its
own. A patch runs once, so a later "Reset to Defaults" stays."""

from sales_desk.settings import SALES_LIST_SETTINGS
from sales_desk.setup.install import apply_settings


def execute():
	apply_settings(SALES_LIST_SETTINGS)
