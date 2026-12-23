const fs = require("fs");
const T = require("../docs/tariq.js");
const job = JSON.parse(fs.readFileSync(0, "utf8"));
const model = T.check(JSON.parse(fs.readFileSync(job.model, "utf8")));
const data = JSON.parse(fs.readFileSync(job.data, "utf8"));
process.stdout.write(JSON.stringify(job.origins.map((o) => T.day(model, data, o))));
