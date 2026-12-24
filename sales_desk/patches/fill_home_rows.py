"""Fill the rows of the Home page of ERPNext 16 again on a site that lost the repeated stock blocks before the widths
came with them (see `sales_desk.home`): the same step, which changes only a block still exactly as shipped and nothing
on a second run."""

from sales_desk.patches.drop_home_repeats import execute  # noqa: F401
