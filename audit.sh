#!/usr/bin/env bash
# Phase 1 – Audit script for AI Ops Copilot

REPORT="audit_report.md"

echo "# AI Ops Copilot – Audit Report" > $REPORT

echo "## Backend API Routers" >> $REPORT
find backend/app/api -name "*.py" -print0 | while IFS= read -r -d '' file; do
  ROUTERS=$(grep -E "router\s*=\s*APIRouter" -n "$file" | wc -l)
  if [ $ROUTERS -gt 0 ]; then
    echo "- $(basename $file) : $ROUTERS router(s)" >> $REPORT
  fi
done

echo "" >> $REPORT
echo "## Backend Models" >> $REPORT
grep -E "class\s+[A-Za-z_]+\(Base\)" -n backend/app/db/models.py | awk -F":" '{print "- " $2}' >> $REPORT

echo "" >> $REPORT
echo "## Services TODO / pass statements" >> $REPORT
grep -R "TODO\|pass" backend/app/services | grep -v "__init__" | awk -F":" '{print "- " $1 ": line " $2}' >> $REPORT

echo "" >> $REPORT
echo "## Frontend components" >> $REPORT
find frontend/src -name "*.tsx" -o -name "*.ts" | while IFS= read -r f; do
  echo "- $(basename $f)" >> $REPORT
done

echo "" >> $REPORT
echo "## Dockerfiles" >> $REPORT
for d in backend frontend; do
  if [ -f $d/Dockerfile ]; then
    echo "- $d/Dockerfile" >> $REPORT
    echo "  Contents:" >> $REPORT
    sed -n '1,20p' $d/Dockerfile | sed 's/^/    /' >> $REPORT
  fi
done

echo "" >> $REPORT
echo "## CI workflow" >> $REPORT
if [ -f .github/workflows/ci.yml ]; then
  echo "- .github/workflows/ci.yml exists" >> $REPORT
  head -n 20 .github/workflows/ci.yml | sed 's/^/  /' >> $REPORT
else
  echo "- CI workflow not found" >> $REPORT
fi

# End of script
