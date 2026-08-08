"""Supply and demand analysis of UK higher education entry, by discipline.

The package is split into three layers:

* ``sources`` / ``fetch``  -- pull the published source archives
* ``ucas`` / ``dfe``       -- turn them into tidy panels
* ``charts`` / ``dashboard`` -- render the interactive output

Nothing outside ``fetch`` touches the network, so the transform and chart
layers can be run offline against ``data/raw``.
"""

__version__ = "0.4.0"
