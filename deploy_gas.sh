#!/bin/bash

# Color codes for pretty printing
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}=======================================${NC}"
echo -e "${BLUE}   CCMS GAS Build & Deployment Script  ${NC}"
echo -e "${BLUE}=======================================${NC}"

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
GAS_PROJECT_DIR="$SCRIPT_DIR/gas-project"
DEPLOYMENT_ID="AKfycbyfQGhV5ceYK07GdeZQq0dmf-zXS2Mb2-JembV-zRmbuXdE_5VjVvPWWekiFrZP_WphFA"

# 1. Choice for tasks data sync
echo -e "${YELLOW}Choose task data embedding option:${NC}"
echo -e " [1] Deploy Code Only (Keep existing Google Drive data - Recommended)"
echo -e " [2] Deploy Code + Update Fallback/Initial Data (embed_data.py)"
echo -e " [3] Deploy Code + FORCE OVERWRITE Google Drive data with local tasks.json (fix_embed.py)"
echo -n "Enter option [1-3] (default: 1): "
read -r option

if [ "$option" = "2" ]; then
    echo -e "\n${BLUE}Running embed_data.py...${NC}"
    python3 "$SCRIPT_DIR/embed_data.py"
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Updated gas-project/Code.gs with fallback data.${NC}"
    else
        echo -e "${RED}✗ Failed running embed_data.py${NC}"
        exit 1
    fi
elif [ "$option" = "3" ]; then
    echo -e "\n${RED}Running fix_embed.py (FORCE OVERWRITE)...${NC}"
    python3 "$SCRIPT_DIR/fix_embed.py"
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Updated gas-project/Code.gs with force overwrite logic.${NC}"
    else
        echo -e "${RED}✗ Failed running fix_embed.py${NC}"
        exit 1
    fi
else
    echo -e "\n${BLUE}Skipping tasks data embedding. Pushing code changes only.${NC}"
fi

# 2. Sync project_schedule.html changes into project_schedule_gas.html (for completeness)
echo -e "\n${BLUE}Regenerating project_schedule_gas.html from project_schedule.html...${NC}"
python3 "$SCRIPT_DIR/convert_gas.py"
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Regenerated project_schedule_gas.html successfully.${NC}"
    # Copy the regenerated file to gas-project/Index.html (the actual file clasp pushes)
    cp "$SCRIPT_DIR/project_schedule_gas.html" "$GAS_PROJECT_DIR/Index.html"
    echo -e "${GREEN}✓ Copied project_schedule_gas.html → gas-project/Index.html.${NC}"
else
    echo -e "${YELLOW}⚠ Warning: convert_gas.py failed, continuing deployment anyway.${NC}"
fi

# 3. Push code to GAS using clasp
echo -e "\n${BLUE}Pushing code to Google Apps Script...${NC}"
cd "$GAS_PROJECT_DIR" || exit 1
npx @google/clasp push -f

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ clasp push failed!${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Code pushed successfully.${NC}"

# 4. Prompt for deployment description
echo -e "\n${YELLOW}Enter deployment description:${NC}"
echo -n "(Default: Update schedule $(date '+%Y-%m-%d %H:%M:%S')): "
read -r desc
if [ -z "$desc" ]; then
    desc="Update schedule $(date '+%Y-%m-%d %H:%M:%S')"
fi

# 5. Deploy new version
echo -e "\n${BLUE}Deploying new version to Google Apps Script...${NC}"
npx @google/clasp deploy -i "$DEPLOYMENT_ID" -d "$desc"

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ clasp deploy failed!${NC}"
    exit 1
fi

echo -e "\n${GREEN}=======================================${NC}"
echo -e "${GREEN}      Deployment Successful! 🎉        ${NC}"
echo -e "${GREEN}=======================================${NC}"
echo -e "Web App URL: ${BLUE}https://script.google.com/macros/s/$DEPLOYMENT_ID/exec${NC}"
echo -e "${BLUE}=======================================${NC}"
