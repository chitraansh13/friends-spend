from flask import Flask, redirect, url_for, render_template, request, session
# from django.conf import settings
# from django.conf.urls.static import static
import mysql.connector as sql
import csv
import uuid
from datetime import datetime

#DB Connection
mycon = sql.connect(host='localhost',user='root',database='friendspend',password='password')
if mycon.is_connected:
    print('Success')
    
cursor=mycon.cursor()

#Create DB if not created
while True:
    try:
        cursor.execute('CREATE TABLE UCreds(UName varchar(50),UEmail varchar(50) PRIMARY KEY,UPhone char(10),Password varchar(50),UCreateTime varchar(50));')
        mycon.commit()
    except:
        break

while True:
    try:
        cursor.execute('CREATE TABLE Trips(TID varchar(40) PRIMARY KEY,TName varchar(50),TDesc varchar(500) ,AdminEmail varchar(50) ,FriendCount INT ,TripCreateTime varchar(50));')
        mycon.commit()
    except:
        break

while True:
    try:
        cursor.execute('CREATE TABLE Spends(SpendID int NOT NULL AUTO_INCREMENT,TID varchar(40) ,STime varchar(50),Payee varchar(50) ,Amount int ,Purpose varchar(100), PRIMARY KEY (SpendID),FOREIGN KEY(TID) REFERENCES trips(TID));')
        mycon.commit()
    except:
        break

# Helper function to check validity of an email
def emailCheck(email):
    check = False
    if email.count("@") == 1:
        listEmail = email.partition("@")
        emailEnd = listEmail[2]
        if emailEnd.count(".") == 1:
            for i in emailEnd.partition("."):
                if len(i)>0:
                    check = True
                else:
                    check = False
        else:
            check = False
    else:
        check = False
    return check

app = Flask(__name__)
app.secret_key = "BGS.NPS.FRIENDSPEND.PROJECT"

# Route for / to login page
@app.route("/")
def base():
    return redirect(url_for("login")) 

# Route for login page
@app.route("/login", methods=["POST","GET"])
def login():
    if request.method == "POST":
        email = request.form["em"]
        password = request.form["pw"]
        action = request.form["action"]
        if action == "Login":
            if email == 'admin@gmail.com':
                if password == 'admin':
                    return redirect(url_for("admin"))
                else:
                    return render_template('login.html', Error = "Entered credentials are wrong")
            else:
                st = "select * from ucreds where UEmail = '{}'".format(email)
                cursor.execute(st)
                A = cursor.fetchall()

                if A==[]:
                    return render_template('login.html', Error = "User does not exist")
                else:         
                    if password == A[0][3]:
                        session['current_user'] = A[0]
                        return redirect(url_for("home"))               
                    else:
                        return render_template('login.html', Error = "Entered credentials are wrong")   
        elif action == "About":
            return redirect(url_for("about"))  
    else:
        return render_template("login.html")

# Route for about page
@app.route("/about", methods=["POST","GET"])
def about():
    f  = open("about.txt",'r')
    about = f.read()
    f.close()
    return render_template('about.html', about = about)

# Route for regsitration page
@app.route("/registration", methods=["POST","GET"])
def registration():
    if request.method == "POST":
        name = request.form["nm"]
        email = request.form["em"]
        phone = request.form["pn"]
        password = request.form["pw"]

        st = "select * from ucreds where UEmail = '{}' OR UPhone = '{}'".format(email,phone)
        cursor.execute(st)
        A = cursor.fetchall()

        if A==[]:
            if len(name) > 0:
                if emailCheck(email) == True and email!='admin@gmail.com':
                    if len(phone) == 10:
                        if len(password)>0:
                            now = datetime.now()
                            current_time = now.strftime("%Y-%m-%d %H:%M:%S")
                            reg_stmt = "INSERT INTO UCreds(UName,UEmail,UPhone,Password,UCreateTime) VALUES(%s,%s,%s,%s,%s)"
                            cursor.execute(reg_stmt,(name,email,phone,password,current_time))
                            mycon.commit()
                            # current_app.currentUser = [name,email,phone]
                            session['current_user'] = [name,email,phone]
                            return redirect(url_for("home"))
                        else:
                            return render_template('registration.html', Error = "Password cannot be empty")
                    else:
                        return render_template('registration.html', Error = "Enter valid phone number")
                else:
                    return render_template('registration.html', Error = "Enter valid email")
            else:
                return render_template('registration.html', Error = "Enter valid name")
        else:
            return render_template('registration.html', Error = "User already exists")
    else:
        return render_template("registration.html")

@app.route("/admin", methods=["GET","POST"])
def admin():
    st = "select * from ucreds;"
    cursor.execute(st)
    A = cursor.fetchall()
    return render_template('admin.html', detailsList = A)


# Route for home page
@app.route("/home", methods=["POST","GET"])
def home(): 
    tripNameIDList = []
    f = open("UserTripList.csv","r",newline="")
    r = csv.reader(f)
    tripInfo = []
    for rec in r:
        if rec[0] == session['current_user'][1]:
            tripInfo = rec[1:]
            break

    for i in tripInfo:
        st = "select TID,TName from trips where TID = '{}'".format(i)
        cursor.execute(st)
        A = cursor.fetchone()
        tripNameIDList.append(A)
    
    return render_template('home.html', Name=session['current_user'][0],Email=session['current_user'][1],Phone=session['current_user'][2],tripNID = tripNameIDList)


# Route for Edit User page
@app.route("/edituserhtml", methods=["GET"])
def edituserhtml():
    return render_template('edit.html', currentuser=session['current_user'][0],userid=session['current_user'][1])
    
# Route for Edit User page
@app.route("/edituser", methods=["POST"])
def edituser():
    action = request.form["action"]
    userID = request.form["userid"]
    
    if action == "Update": 
        newName = request.form["newName"]
        oldPw = request.form["oldPw"]
        newPw = request.form["newPw"]
        if (len(oldPw) == 0 or len(newPw) == 0 or len(newName) == 0):
            return render_template('edit.html', currentuser=session['current_user'][0],userid=session['current_user'][1],error="Name or Password cannot be empty")
        else:
            st = "select * from ucreds where UEmail = '{}'".format(userID)
            cursor.execute(st)
            A = cursor.fetchall()

            if A==[]:
                #This condition should never arise
                return render_template('edit.html', currentuser=session['current_user'][0],userid=session['current_user'][1],error= "User does not exist")
            else:         
                if oldPw == A[0][3]:
                    update_stmt = "UPDATE UCreds SET UName = %s, Password = %s WHERE UEmail = %s"
                    cursor.execute(update_stmt,(newName,newPw,userID))
                    mycon.commit()
                    session['current_user'] = ["","",""] #logout the user               
                else:
                    return render_template('edit.html', currentuser=session['current_user'][0],userid=session['current_user'][1],error= "Old password is incorrect") 
    elif action == "Delete User":
        delete_stmt = "DELETE FROM UCreds WHERE UEmail = %s"
        cursor.execute(delete_stmt,(userID,))
        mycon.commit()
        session['current_user'] = ["","",""] #logout the user

    return redirect(url_for("login"))

# Route for Trip Creation page
@app.route("/tripmakinghtml", methods=["GET"])
def tripmakinghtml():
    return render_template('tripmaking.html')

# Route for Trip Creation Form Submission
@app.route("/tripmaking", methods=["POST","GET"])
def tripmaking():
    tripName = request.form["tn"]
    desc = request.form["desc"]
    fmailstr = request.form["frndmail"]
    friendMailTuple = fmailstr.split(',')
    friendMailList = [session['current_user'][1]]

    for i in friendMailTuple:
        i = i.replace(" ","")
        if i not in friendMailList:
            if emailCheck(i) == True:  
                friendMailList.append(i)
            else:
                return render_template('tripmaking.html', Error = "Enter valid email ID: "+i)

    #Create a unique trip ID and capture current time
    tripId = str(uuid.uuid4())
    now = datetime.now()
    current_time = now.strftime("%Y-%m-%d %H:%M:%S")

    #Insert into DB
    trip_stmt = "INSERT INTO Trips(TID,TName,TDesc,AdminEmail,FriendCount,TripCreateTime) VALUES(%s,%s,%s,%s,%s,%s)"
    enterTuple = (tripId,tripName,desc,session['current_user'][1],len(friendMailList),current_time)
    cursor.execute(trip_stmt,enterTuple)
    mycon.commit()

    #Writing to CSV file in the following format
    #TripID, Number of friends, friend1, friend2,...
    f = open("TripList.csv","a",newline="")
    csvw = csv.writer(f)
    csvRowList = [tripId,len(friendMailList)]
    for rec in friendMailList:
        csvRowList.append(rec)
    csvw.writerow(csvRowList)

    #Creating CSV for UserTripList in following format
    #email,tripID1, tripID2,...
    f = open("UserTripList.csv","r+",newline="")
    r = csv.reader(f)
    w = csv.writer(f)
    friendMailListCopy = []
    for i in friendMailList:
        friendMailListCopy.append(i)
    tempList = []
    for rec in r:
        if rec[0] in friendMailList:
            rec.append(tripId)
            friendMailListCopy.remove(rec[0])
        tempList.append(rec)
    for i in friendMailListCopy:
        tempList.append([i,tripId])
    f.seek(0)
    for i in tempList:
        w.writerow(i)
    f.close()

    # Enter dummy spend entries for all users for easy calculations
    for i in friendMailList:
        inpt_stmt = "INSERT INTO Spends(TID,STime,Payee,Amount,Purpose) VALUES(%s,%s,%s,%s,%s)"
        now = datetime.now()
        current_time = now.strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(inpt_stmt,(tripId,current_time,i,0,""))
        mycon.commit()
        
    return render_template('trip.html',tripID = tripId, tripName = tripName, tripDesc = desc,friends = friendMailList)

# Route for Trip page
@app.route("/trip", methods=["POST","GET"])
def trip():
    tripID = request.form["tripID"]
    amount = request.form["money"]
    payee = request.form["payee"]
    purpose = request.form["purpose"]

    #Capture current time
    now = datetime.now()
    current_time = now.strftime("%Y-%m-%d %H:%M:%S")

    inpt_stmt = "INSERT INTO Spends(TID,STime,Payee,Amount,Purpose) VALUES(%s,%s,%s,%s,%s)"
    cursor.execute(inpt_stmt,(tripID,current_time,payee,amount,purpose))
    mycon.commit()

    #Read from CSV to get participant list
    f = open("TripList.csv","r",newline="")
    csvr = csv.reader(f)
    tripInfo = []
    for rec in csvr:
        if rec[0] == tripID:
            tripInfo = rec
    friends = tripInfo[2:]

    st = "select * from trips where TID = '{}'".format(tripID)
    cursor.execute(st)
    A = cursor.fetchall()

    return render_template('trip.html',tripID = tripID, tripName = A[0][1], tripDesc = A[0][2],friends = friends)


#Route for Summary page
@app.route("/summary", methods=["GET","POST"])
def summary():
    tripID = request.args.get('tripID')
    if tripID == None: 
        tripID = request.form["tripID"]

    st = "select * from trips where TID = '{}'".format(tripID)
    cursor.execute(st)
    A = cursor.fetchone()

    tripName = A[1]
    totalUsers = int(A[4])

    st = "select TID, Payee, SUM(Amount) from spends where TID = '{}' group by Payee;".format(tripID)
    cursor.execute(st)
    individualSumDetailsDB = cursor.fetchall()

    st = "select TID, SUM(Amount) from spends where TID = '{}';".format(tripID)
    cursor.execute(st)
    totalSumDetails = cursor.fetchone()

    moneySplit = totalSumDetails[1]/totalUsers

    individualSumDetailsList = []
    
    for i in individualSumDetailsDB:
        balanceString = "Perfect"
        if (moneySplit-i[2] < 0):
            balanceString = "To Get:  ₹ {:.2f}".format((moneySplit-i[2])*(-1))
        elif (moneySplit-i[2] > 0):
            balanceString = "To Pay:  ₹ {:.2f}".format(moneySplit-i[2])
        
        individualSumDetailsList.append([i[1],str("₹ {:.2f}").format(i[2]),balanceString])

    return render_template('summary.html', detailsList = individualSumDetailsList,tripName = tripName,totalMoney=str("₹ {:.2f}").format(totalSumDetails[1]),totalPersonal=str("₹ {:.2f}").format(moneySplit))

# To run the Flask application
if __name__ == "__main__":
    app.run()
