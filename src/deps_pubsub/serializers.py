#
# Copyright © 2021 EPAM Systems, Inc. All Rights Reserved. All information contained herein is, and remains the
# property of EPAM Systems, Inc. and/or its suppliers and is protected by international intellectual
# property law. Dissemination of this information or reproduction of this material is strictly forbidden,
# unless prior written permission is obtained from EPAM Systems, Inc
#

import json
from typing import Any, Dict


def serialize_message(message: Dict[str, Any]) -> str:
    return json.dumps(message)


def deserialize_message(message: bytes) -> Dict[str, Any]:
    return json.loads(message)
