// Windows Script Host
var term = "2027-03";
var code = "05685";
var source = "https://www.reg.uci.edu/perl/WebSoc?YearTerm=" + term +
    "&CourseCodes=" + code + "&Submit=Display+Web+Results";
var webreg = "https://www.reg.uci.edu/registrar/soc/webreg.html";
var message = "UCI course " + code + " is OPEN.";

function cellText(html) {
    return html.replace(/<[^>]*>/g, " ").replace(/&(nbsp|#160|#xa0);/ig, " ")
        .replace(/\s+/g, " ").replace(/^ | $/g, "").toUpperCase();
}

function getStatus(html) {
    var rows = html.split(/<tr\b[^>]*>/i);
    for (var i = 1; i < rows.length; i++) {
        var body = rows[i].split(/<\/tr\s*>/i)[0];
        var parts = body.split(/<td\b[^>]*>/i);
        if (parts.length < 6 || cellText(parts[1]).split(" ")[0] !== code) continue;
        var status = cellText(parts[parts.length - 1].split(/<\/td\s*>/i)[0]).replace(/\s/g, "");
        if (/^(OPEN|FULL|WAITL|NEWONLY|CANCELLED)$/.test(status)) return status;
    }
    throw new Error("Could not confirm the status of " + code);
}

function retryAfter(reply) {
    try {
        var value = reply.GetResponseHeader("Retry-After");
        if (/^\d+$/.test(value)) return Number(value) * 1000;
        return Math.max(0, Date.parse(value) - new Date().getTime()) || 0;
    } catch (ignore) { return 0; }
}

function notify(shell) {
    WScript.Echo(message);
    try { shell.Run(webreg); } catch (err) { WScript.Echo("Open WebReg manually: " + webreg); }
    // Keep polling while the popup is visible.
    shell.Run('"' + WScript.FullName + '" //nologo //E:JScript "' +
              WScript.ScriptFullName + '" alert', 0, false);
}

function run() {
    if (!/^\d{4}-\d{2}$/.test(term) || !/^\d{5}$/.test(code)) {
        throw new Error("Use a YYYY-MM term and five-digit course code");
    }
    var shell = new ActiveXObject("WScript.Shell");
    if (WScript.Arguments.length && WScript.Arguments.Item(0) === "alert") {
        try { new ActiveXObject("SAPI.SpVoice").Speak(message); } catch (ignore) {}
        shell.Popup(message, 60, "UCI Seat Watcher", 64 + 4096);
        return;
    }
    WScript.Echo(term + " | " + code + " | 10-second checks. Ctrl+C to stop.");
    var previous = "", failures = 0;
    while (true) {
        var start = new Date().getTime(), delay = 10000, serverDelay = 0;
        try {
            var reply = new ActiveXObject("WinHttp.WinHttpRequest.5.1");
            reply.SetTimeouts(5000, 5000, 5000, 8000);
            reply.Open("GET", source, false);
            reply.SetRequestHeader("Cache-Control", "no-cache");
            reply.Send();
            if (reply.Status === 401 || reply.Status === 403) {
                WScript.Echo("WebSOC denied access. Monitoring stopped.");
                WScript.Quit(1);
            }
            if (reply.Status !== 200) {
                serverDelay = retryAfter(reply);
                throw new Error("WebSOC HTTP " + reply.Status);
            }
            var current = getStatus(reply.ResponseText);
            WScript.Echo(new Date().toLocaleTimeString() + "  " + code + "  " + current);
            if (current === "OPEN" && previous !== "OPEN") notify(shell);
            previous = current;
            failures = 0;
            delay = Math.max(0, delay - (new Date().getTime() - start));
        } catch (err) {
            failures++;
            delay = Math.max(serverDelay, Math.min(300000, 10000 * Math.pow(2, Math.min(5, failures))));
            WScript.Echo(err.message + " Retrying in " + Math.ceil(delay / 1000) + " seconds.");
        }
        while (delay > 0) {
            var chunk = Math.min(delay, 60000);
            WScript.Sleep(chunk);
            delay -= chunk;
        }
    }
}
if (typeof WScript !== "undefined") run();
