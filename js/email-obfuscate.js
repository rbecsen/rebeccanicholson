// Assembles the email address from parts at runtime, rather than
// writing it out in the HTML/JS source as plain text. This is not
// bulletproof against every scraper, but it stops simple ones that
// just regex-match static page source for "name@domain" patterns.
//
// With JavaScript disabled, visitors still see the readable
// "rebecca [dot] nicholson [at] ..." fallback already in the HTML —
// it just won't be a clickable link.

(function () {
    var el = document.getElementById("email-display");
    if (!el) return;

    // Edit these parts if the address changes — nothing else to update.
    var user = ["rebecca", "nicholson"].join(".");
    var domain = ["northumbria", "ac", "uk"].join(".");
    var address = user + "@" + domain;

    var link = document.createElement("a");
    link.href = "mailto:" + address;
    link.textContent = address;
    link.className = "text-primary";

    el.textContent = "";
    el.appendChild(link);
})();
