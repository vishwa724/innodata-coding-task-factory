
<<<<<<< SEARCH src/click/types.py
from __future__ import annotations

import abc
import collections.abc as cabc
import enum
import os
import stat
import sys
import typing as t
import uuid
from datetime import datetime
from gettext import gettext as _
from gettext import ngettext

from ._compat import _get_argv_encoding
from ._compat import open_stream
from .exceptions import BadParameter
from .utils import _LazyFile
from .utils import _safecall
from .utils import format_filename
=======
from __future__ import annotations

import abc
import collections.abc as cabc
import enum
import os
import re
import stat
import sys
import typing as t
import uuid
from datetime import datetime
from datetime import timedelta
from gettext import gettext as _
from gettext import ngettext

from ._compat import _get_argv_encoding
from ._compat import open_stream
from .exceptions import BadParameter
from .utils import _LazyFile
from .utils import _safecall
from .utils import format_filename
>>>>>>> REPLACE
