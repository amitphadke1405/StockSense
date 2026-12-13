# StockSense

**Let evidence guide your instinct.**

StockSense helps you check a stock market idea before you put real money in it.

A strategy is a simple rule for when to buy and when to sell. A rule may have made money in the past only because it got lucky. StockSense tests your rule on old stock prices and tells you whether the result looks like real skill or just luck.

## What it does

- **Tests a strategy** on the stock you choose,and tells you if the result can be trusted.
- **Ranks the strategies**,so you can see which ones did better on that stock.
- **Shows how long-term investments did in the past**,such as investing every month or all at once.You don't need to know any trading rules to use it.

## Why I made this

Testing a rule on old prices is easy, but the result can fool you:

- If you try many rules, one of them will do well just by chance.
- Buying and selling has charges, which eat into your profit.
- A rule can look good, while simply keeping the stock would have done better.

This is a tool that is honest about these things.

## How you can use it

First, choose a stock from our list of Indian (NSE) stocks.

### Test a strategy

Pick a strategy, the dates and your starting money. StockSense shows how your money would have grown, how much it fell in bad times and how this compares with just keeping the stock.

### Rank the strategies

See all the strategies side by side for your stock. Each one gets a simple verdict, warnings if something looks doubtful, and what it says today: buy, hold, sell or stay out.

| Verdict | What it means |
| --- | --- |
| Promising | Strong signs that it is more than luck. |
| Uncertain | Some good signs, but luck cannot be ruled out. |
| Not enough evidence | It made gains for its risk, but they could easily be luck. |
| No edge / No OOS edge | No reward for the risk taken. "OOS" means the recent period. |
| Baseline | Buy and hold, which the others are compared with. |

### Plan a long-term investment

- Compare investing every month (SIP) with investing all at once.
- See the worst fall and how long the recovery took.
- Compare your stock or a group of stocks with the Nifty 50.

## The strategies

| Strategy | What it does |
| --- | --- |
| Buy and hold | Buy once and keep it. Other strategies are compared with this. |
| Moving average | Keep the stock while its price is above its recent average. |
| Momentum | Keep the stock if it has been rising in the past months. |
| Mean reversion | Buy after a sharp fall, and sell when the price comes back to normal. |

## How it stays honest

- A strategy can only see prices up to the day it is deciding.It cannot peek at the future.
- Trades happen at the next day's opening price.
- Different possible Charges are also considered.
- It keeps count of how many rules you tried,because more tries mean more chances of getting lucky.
- It checks whether a rule picked on older data still works on newer data.

## How to run it

You need [Python 3.11 or newer](https://www.python.org/downloads/) and an internet connection. On Windows, tick "Add python.exe to PATH" while installing Python.

Download the zip from the **Releases** page and extract it.

**Windows:** double-click `start.bat`.

**Linux or WSL:** open a terminal in the project folder and run:

```bash
sudo apt install python3-venv
bash start.sh
```

If you still see a venv error, install the package for your Python version, for example `python3.12-venv`.

The first run takes a few minutes. Next time, run the same file again. To get newer prices, use **Update prices** in the sidebar.

<details>
<summary>If the start file does not work</summary>

Run these inside the project folder.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
python scripts/download_data.py
streamlit run app/dashboard.py
```

If PowerShell blocks the second line, run `Set-ExecutionPolicy -Scope Process RemoteSigned` and try again.

Linux or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
python scripts/download_data.py
streamlit run app/dashboard.py
```

</details>

## Keep in mind

- Past results do not promise future results.
- The stock list has companies I picked based on current market and resources.
- Prices come from Yahoo Finance and may have mistakes.

More details are in [assumptions and limitations](docs/Assumptions_And_Limitations.md).

This is a student project made for learning. It is **not an investment advice**.

## For other students/developers

After the manual steps above:

```bash
pip install -e ".[dev]"
pytest
```

```
app/              the dashboard
config/           list of stocks
scripts/          download and check data
src/stocksense/   main code
tests/            tests
docs/             project notes
```

To add a stock, write its NSE symbol in `config/universe.txt` and run `python scripts/download_data.py` again.

## About me

Amit Phadke, Second Year B.Tech Computer Engineering, VJTI<br>
GitHub: [amitphadke1405](https://github.com/amitphadke1405)