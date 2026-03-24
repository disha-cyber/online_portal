let time = 60 * 60;

function countdown() {
    let minutes = Math.floor(time / 60);
    let seconds = time % 60;

    document.getElementById("timer").innerHTML =
        minutes + ":" + (seconds < 10 ? "0" : "") + seconds;

    if (time <= 0) {
        document.forms[0].submit();
    }

    time--;
}

setInterval(countdown, 1000);