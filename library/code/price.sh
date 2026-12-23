#!/bin/sh
cents=2000
printf '%d.%02d\n' $((cents / 100)) $((cents % 100))
