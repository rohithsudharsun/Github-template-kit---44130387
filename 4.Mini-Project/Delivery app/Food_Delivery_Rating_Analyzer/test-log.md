# Test Log

## Automated checks

- [ ] Python syntax compilation passes.
- [ ] Dataset loads and has 150 records.
- [ ] Required CSV columns are present.
- [ ] Missing numeric values are converted safely.
- [ ] Restaurant averages are calculated with Pandas.
- [ ] Delivery-rating correlation is calculated.
- [ ] Empty or invalid CSV produces an appropriate message.

## AI checks

- [ ] Missing Groq key is handled before API calls.
- [ ] Only low-rating comments are sent for root-cause classification.
- [ ] AI categories are restricted to Food, Delivery, Packaging, Price, and Other.
- [ ] Invalid AI responses do not silently pass validation.
- [ ] Improvement reports contain three practical suggestions.
- [ ] Negative-review replies are polite and do not blame named delivery partners.

## Dashboard checks

- [ ] Project title and introduction appear.
- [ ] Total orders metric appears.
- [ ] Overall food rating metric appears.
- [ ] Overall delivery rating metric appears.
- [ ] Restaurant scorecards appear.
- [ ] Rating distribution chart appears.
- [ ] Root-cause chart appears after AI analysis.
- [ ] Delivery-time chart appears.
- [ ] Improvement reports appear after generation.
- [ ] Five negative reviews and replies appear.
