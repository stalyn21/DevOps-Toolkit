#!/bin/bash
cd $1
tar c * 2>/dev/null | gzip > $2
echo "Backup finished"
