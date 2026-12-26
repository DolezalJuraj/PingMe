import subprocess
import time
import tkinter
okno = tkinter.Tk()
okno.title("PingMe")
canvas = tkinter.Canvas(width=300, height=250, bg="white")
canvas.pack()
canvas.mainloop()


def sendMsg(t: str, user: str = "Juraj", server: str | None = None) -> bool:
    cmd = ["msg"]
    if server:
        cmd.append(f"/server:{server}")
    cmd.extend([user, t])

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="cp852",
        errors="replace",
        check=False,
    )

    if result.returncode != 0:
        err = (result.stderr or result.stdout).strip()
        print(f"Chyba pri odosielaní správy ({result.returncode}): {err}")
        return False
    return True

done = False

while not done:
    # Spustí CMD v novom okne a vykoná príkaz (napr. ping v nekonečnej slučke)
    process = subprocess.Popen(
        ["cmd.exe", "/c", "ping -t 1.1.1.1 > dump.txt"],
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    try:
        time.sleep(60)
    finally:
        # Ukončí cmd.exe aj všetky jeho podprocesy (/T = tree, /F = force)
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    f = open("dump.txt", "r")

    lines = f.readlines()
    sum = 0
    cnt = 0
    for line in lines:
        if "time=" in line:
            x = line.split(" ")
            sum += int(x[4][5:][:-2])
            cnt += 1
    avg = sum // cnt

    f.close()

    if avg > 100:
        print(f"Falied...({avg}ms from {cnt} cases)")
    else:
        done = True
        sendMsg(f"Done ({avg}ms)")
