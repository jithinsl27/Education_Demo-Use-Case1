/**
 * Gen AI for Education: certificate download log + daily email digest.
 *
 * Where it runs: in a Google Sheet you own (Extensions -> Apps Script). Free.
 * What it does:
 *   1. The playground sends the faculty member's name, institution, venue and
 *      certificate ID here when they download their e-certificate. Each one is
 *      saved as a row in the "Certificates" tab.
 *   2. Every day at about 10 PM India time it emails TO a table of the new
 *      downloads since the last email. If there were none, no email is sent.
 *
 * Setup (once):
 *   - Paste this file into Extensions -> Apps Script, save.
 *   - Choose "setup" in the toolbar and click Run (allow the permissions).
 *   - Deploy -> New deployment -> Web app, Execute as: Me,
 *     Who has access: Anyone -> Deploy. Copy the Web app URL into
 *     REPORT_URL in docs/index.html.
 *   - Optional test: run "sendDailyDigest" to get the email now.
 */

const TO = "jithinlites@gmail.com";
const TZ = "Asia/Kolkata";
const TAB = "Certificates";
const HEADERS = ["Received (IST)", "Name", "Institution", "Venue", "Certificate ID",
                 "Completed on", "Use cases", "Downloaded as", "Emailed on"];

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(TAB);
  if (!sh) {
    sh = ss.insertSheet(TAB);
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
  }
  return sh;
}

// Text from the web goes into the sheet as plain text, never as a formula.
function clean_(v, max) {
  const s = String(v == null ? "" : v).replace(/[\r\n\t]+/g, " ").trim().slice(0, max || 120);
  return /^[=+\-@]/.test(s) ? "'" + s : s;
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  const row = [
    Utilities.formatDate(new Date(), TZ, "dd MMM yyyy, hh:mm a"),
    clean_(p.name, 60), clean_(p.org, 80), clean_(p.venue, 80), clean_(p.certId, 20),
    clean_(p.date, 30), clean_(p.usecases, 10), clean_(p.format, 10), ""
  ];
  if (!row[1]) return ContentService.createTextOutput("missing name");
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const sh = sheet_();
    const last = sh.getLastRow();
    if (last > 1) {
      // Same certificate downloaded again (e.g. PNG and then PDF): add the format, don't add a row.
      const ids = sh.getRange(2, 5, last - 1, 1).getValues();
      for (let i = 0; i < ids.length; i++) {
        if (row[4] && ids[i][0] === row[4]) {
          const cell = sh.getRange(i + 2, 8), had = String(cell.getValue());
          if (had.indexOf(row[7]) < 0) cell.setValue(had ? had + ", " + row[7] : row[7]);
          return ContentService.createTextOutput("ok");
        }
      }
    }
    sh.appendRow(row);
  } finally {
    lock.releaseLock();
  }
  return ContentService.createTextOutput("ok");
}

function doGet() {
  return ContentService.createTextOutput("Certificate log is running.");
}

function sendDailyDigest() {
  const sh = sheet_();
  const n = sh.getLastRow() - 1;
  if (n < 1) return;
  const rows = sh.getRange(2, 1, n, HEADERS.length).getDisplayValues();
  const pending = [];
  rows.forEach(function (r, i) { if (!r[8]) pending.push({ r: r, row: i + 2 }); });
  if (!pending.length) return;

  const today = Utilities.formatDate(new Date(), TZ, "d MMMM yyyy");
  const esc = function (s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/^'/, ""); };
  const cols = [1, 2, 3, 4, 7, 0];
  const head = ["Name", "Institution", "Venue", "Certificate ID", "Downloaded as", "Received (IST)"];
  const td = "border:1px solid #d0d5e0;padding:6px 10px;text-align:left";
  const html =
    "<p>Hello Jithin,</p><p><b>" + pending.length + "</b> faculty member(s) downloaded their " +
    "Gen AI for Education e-certificate since the last email:</p>" +
    "<table style='border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px'><tr>" +
    head.map(function (h) { return "<th style='" + td + ";background:#eef1fb'>" + h + "</th>"; }).join("") + "</tr>" +
    pending.map(function (p) {
      return "<tr>" + cols.map(function (c) { return "<td style='" + td + "'>" + esc(p.r[c]) + "</td>"; }).join("") + "</tr>";
    }).join("") +
    "</table><p>Total certificates so far: <b>" + n + "</b>. Full list: " +
    "<a href='" + SpreadsheetApp.getActiveSpreadsheet().getUrl() + "'>Google Sheet</a></p>";
  const text = pending.map(function (p) {
    return "- " + p.r[1] + " | " + p.r[2] + " | " + p.r[3] + " | ID " + p.r[4] + " | " + p.r[0];
  }).join("\n");

  MailApp.sendEmail({
    to: TO,
    subject: "Gen AI for Education: " + pending.length + " certificate(s) downloaded, " + today,
    body: pending.length + " new certificate download(s):\n\n" + text,
    htmlBody: html
  });
  const stamp = Utilities.formatDate(new Date(), TZ, "dd MMM yyyy, hh:mm a");
  pending.forEach(function (p) { sh.getRange(p.row, 9).setValue(stamp); });
}

// Run once: creates the sheet tab and the daily 10 PM (India time) email trigger.
function setup() {
  sheet_();
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === "sendDailyDigest") ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger("sendDailyDigest").timeBased().everyDays(1).atHour(22).nearMinute(0)
    .inTimezone(TZ).create();
}
