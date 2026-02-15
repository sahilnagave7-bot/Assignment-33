import psutil
import os
import sys
import time
import schedule
import smtplib
from email.message import EmailMessage

def GetTopProcesses(data, key, count=5):
    numeric = [p for p in data if isinstance(p.get(key), (int,float))]
    return sorted(numeric, key=lambda x: x[key], reverse=True)[:count]

def CollectAdvancedProcessInfo():
    processes = []

    for p in psutil.process_iter():
        try:
            p.cpu_percent()
        except:
            pass

    time.sleep(0.2)

    for proc in psutil.process_iter(attrs=["pid","name","username"]):
        try:
            info = proc.as_dict(attrs=["pid","name","username"])

            info["cpu_percent"] = proc.cpu_percent(None)
            info["memory_percent"] = proc.memory_percent()

            info["threads"] = proc.num_threads()

            try:
                info["open_files"] = len(proc.open_files())
            except:
                info["open_files"] = "Access Denied"

            mem = proc.memory_info()
            info["rss"] = mem.rss / (1024*1024)   # MB
            info["vms"] = mem.vms / (1024*1024)   # MB

            processes.append(info)

        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return processes

def SendMail(receiver, logfile, ProcessData):
    sender = "@gmail.com"
    app_password = "Password"

    msg = EmailMessage()
    msg["Subject"] = "System Surveillance Report"
    msg["From"] = sender
    msg["To"] = receiver

    summary = f"\nTotal Processes : {len(ProcessData)}\n\n"

    summary += "Top CPU Processes:\n"
    for p in GetTopProcesses(ProcessData,"cpu_percent"):
        summary += f"{p['name']} -> {p['cpu_percent']:.2f}%\n"

    summary += "\nTop Memory Processes:\n"
    for p in GetTopProcesses(ProcessData,"memory_percent"):
        summary += f"{p['name']} -> {p['memory_percent']:.2f}%\n"

    summary += "\nTop Thread Processes:\n"
    for p in GetTopProcesses(ProcessData,"threads"):
        summary += f"{p['name']} -> {p['threads']} threads\n"

    summary += "\nTop Open File Processes:\n"
    for p in GetTopProcesses(ProcessData,"open_files"):
        summary += f"{p['name']} -> {p['open_files']} files\n"

    msg.set_content(summary)

    with open(logfile,"rb") as f:
        msg.add_attachment(f.read(),maintype="application",
                           subtype="octet-stream",
                           filename=os.path.basename(logfile))

    server = smtplib.SMTP_SSL("smtp.gmail.com",465)
    server.login(sender, app_password)
    server.send_message(msg)
    server.quit()

def CreateLog(FolderName, ReceiverMail):
    Border = "-"*60

    if not os.path.exists(FolderName):
        os.mkdir(FolderName)

    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
    FileName = os.path.join(FolderName,f"Marvellous_{timestamp}.log")

    fobj = open(FileName,"w")

    fobj.write(Border+"\n")
    fobj.write("MARVELLOUS PLATFORM SURVEILLANCE SYSTEM\n")
    fobj.write("Log time : "+time.ctime()+"\n")
    fobj.write(Border+"\n\n")

    fobj.write(f"CPU Usage : {psutil.cpu_percent()} %\n")
    fobj.write(f"RAM Usage : {psutil.virtual_memory().percent} %\n")
    fobj.write(Border+"\n")

    fobj.write("\nDisk Usage:\n")
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            fobj.write(f"{part.mountpoint} -> {usage.percent}% used\n")
        except:
            pass

    net = psutil.net_io_counters()
    fobj.write("\nNetwork Usage:\n")
    fobj.write(f"Sent : {net.bytes_sent/(1024*1024):.2f} MB\n")
    fobj.write(f"Recv : {net.bytes_recv/(1024*1024):.2f} MB\n")
    fobj.write(Border+"\n")

    ProcessData = CollectAdvancedProcessInfo()

    fobj.write("\n=========== PROCESS REPORT ===========\n")
    for p in ProcessData:
        fobj.write(f"\nName : {p['name']}\n")
        fobj.write(f"PID : {p['pid']}\n")
        fobj.write(f"User : {p['username']}\n")
        fobj.write(f"CPU % : {p['cpu_percent']:.2f}\n")
        fobj.write(f"Memory % : {p['memory_percent']:.2f}\n")
        fobj.write(f"Threads : {p['threads']}\n")
        fobj.write(f"Open Files : {p['open_files']}\n")
        fobj.write(f"RSS Memory : {p['rss']:.2f} MB\n")
        fobj.write(f"VMS Memory : {p['vms']:.2f} MB\n")
        fobj.write(Border+"\n")

    fobj.write("\n===== TOP 10 MEMORY PROCESSES =====\n")
    for p in GetTopProcesses(ProcessData,"memory_percent",10):
        fobj.write(f"{p['name']} ({p['pid']}) -> {p['memory_percent']:.2f}%\n")

    fobj.close()

    SendMail(ReceiverMail, FileName, ProcessData)

def main():
    if len(sys.argv) != 4:
        print("Usage : PlatformSurveillance.py LogFolder ReceiverEmail IntervalMinutes")
        exit()

    Folder = sys.argv[1]
    ReceiverMail = sys.argv[2]
    Interval = int(sys.argv[3])

    print("Platform Surveillance Started...")

    schedule.every(Interval).minutes.do(CreateLog, Folder, ReceiverMail)

    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    main()

# Command Line
# python Assignment33c.py MarvellousLogs omkashid11111@gmail.com 1