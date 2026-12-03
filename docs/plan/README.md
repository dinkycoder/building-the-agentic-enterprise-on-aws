# The lab plan PDF

`lab-plan.pdf` is exported from the Lab Plan doc and then passed through `tools/pdf/checkboxes.py`, which lays a clickable checkbox over every checklist box the export draws. Every revision goes through that step, because a raw export has boxes you can see but not tick:

```
make plan-pdf EXPORT=path/to/export.pdf
```

The command writes `docs/plan/lab-plan.pdf` and clicks each checkbox through PDFium, the PDF engine inside Chrome and Edge, before it reports success. The same click test runs on GitHub for every push that touches a PDF under `docs/`, so a revision with dead checkboxes shows as a failed check.

Tick the boxes in a PDF app that fills forms, such as Microsoft Edge, Google Chrome, Firefox or Adobe Acrobat Reader, and save the file to keep the ticks. File previews inside other apps and websites often show the boxes without letting you click them.
