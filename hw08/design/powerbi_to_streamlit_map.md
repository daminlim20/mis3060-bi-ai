# Power BI → Streamlit map

| Assignment 7 (Power BI) | Assignment 8 (Streamlit) | File |
|---|---|---|
| Report | App (`st.navigation`) | `streamlit_app.py` |
| Page 1: Growth Drivers (`a7_page1_growth_drivers.png`) | Growth Overview | `app_pages/1_growth_overview.py` |
| Page 2: Segment Detail, drill-through (`a7_page2_segment_detail.png`) | Advisor Explorer (drill into an advisor) | `app_pages/2_advisor_explorer.py` |
| (not in Power BI) | Client Explorer | `app_pages/3_client_explorer.py` |
| (not in Power BI) | About | `app_pages/4_about.py` |
| Slicers | Sidebar widgets with `key=` | `streamlit_app.py` |
| Card | `st.metric` | all pages |
| Bar / line chart | Plotly (`go.Bar`, `go.Scatter`) | pages + `wildcat/ui.py` |
| Table / matrix | `st.dataframe` + `st.column_config` | Advisor, Client Explorer |
| DAX measures | Python functions | `wildcat/metrics.py` |
| Power Query / model | `load_tables`, `build_monthly`, `client_snapshots` | `wildcat/data.py` |
| Reconciliation script | `pytest` tests | `tests/test_metrics.py` |

The visual-by-visual mapping, with what was added or changed, is in `../spec.md` §2. The side-by-side image is `side_by_side_growth.png`.
