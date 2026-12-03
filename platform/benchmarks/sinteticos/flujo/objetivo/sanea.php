<?php
$h = escapeshellarg($_GET["h"]);
system("ping -c 1 " . $h);
