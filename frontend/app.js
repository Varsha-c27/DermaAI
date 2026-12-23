// ============================================================

// DERMAAI FRONTEND

// Live Camera + Gallery + FastAPI AI Analysis + Saved Reports

// ============================================================

const API_BASE_URL = "http://127.0.0.1:8000";
console.log("DERMAAI APP.JS LOADED");
let selectedFile = null;

let cameraStream = null;

let selectedRole = null;

let capturedImageDataUrl = null;
let savedReports = [];


// ============================================================

// DOM ELEMENTS

// ============================================================

const welcomeScreen = document.getElementById("welcomeScreen");

const userScreen = document.getElementById("userScreen");

const doctorScreen = document.getElementById("doctorScreen");

const resultsScreen = document.getElementById("resultsScreen");

const openCameraButton = document.getElementById("openCameraButton");

const galleryInput = document.getElementById("galleryInput");

const cameraSection = document.getElementById("cameraSection");

const cameraVideo = document.getElementById("cameraVideo");

const cameraCanvas = document.getElementById("cameraCanvas");

const captureButton = document.getElementById("captureButton");

const closeCameraButton = document.getElementById("closeCameraButton");

const cameraStatus = document.getElementById("cameraStatus");

const previewSection = document.getElementById("previewSection");

const previewImage = document.getElementById("previewImage");

const analyzeButton = document.getElementById("analyzeButton");

const uploadStatus = document.getElementById("uploadStatus");
const reportSearchInput =
    document.getElementById(
        "reportSearchInput"
    );

const reportFilterSelect =
    document.getElementById(
        "reportFilterSelect"
    );

const reportsList =
    document.getElementById(
        "reportsList"
    );


// ============================================================

// SCREEN MANAGEMENT

// ============================================================

function showScreen(screenId) {

    document

        .querySelectorAll(".screen")

        .forEach(screen => {

            screen.classList.remove("active");

        });

    const target = document.getElementById(screenId);

    if (target) {

        target.classList.add("active");

    }

}



// ============================================================

// ROLE SELECTION

// ============================================================

function selectRole(role) {

    stopCamera();

    selectedRole = role;

    showAuthScreen();
}

window.selectRole = selectRole;



// ============================================================

// AUTHENTICATION SCREEN

// ============================================================

function showAuthScreen() {

    let authScreen =

        document.getElementById("authScreen");

    if (!authScreen) {

        authScreen =

            document.createElement("div");

        authScreen.id =

            "authScreen";

        authScreen.className =

            "screen";

        authScreen.innerHTML = `

            \<div class="login-container">

                \<h1>DermaAI\</h1>

                \<h2 id="authTitle">

                    Login

                \</h2>

                \<p id="authSubtitle">

                    Login to your account.

                \</p>

                \<input

                    type="text"

                    id="authUsername"

                    placeholder="Username"

                    autocomplete="username"

                >
		<input
    		    type="email"
                    id="authEmail"
                    placeholder="Email address"
                    autocomplete="email"
                >
		
		<input
    		    type="text"
                    id="authOTP"
    		    placeholder="6-digit OTP"
    		    inputmode="numeric"
    		    maxlength="6"
    		    style="display:none;"
		>

		<input
    		    type="password"
    	     	    id="authNewPassword"
   		    placeholder="New password"
   		    autocomplete="new-password"
    		    style="display:none;"
		>

		<input
    		    type="password"
    		    id="authConfirmPassword"
    		    placeholder="Confirm new password"
    		    autocomplete="new-password"
    		    style="display:none;"
		>

                \<input

                    type="password"

                    id="authPassword"

                    placeholder="Password"

                    autocomplete="current-password"

                >

		<button
                    id="authPrimaryButton"
                    type="button"
                >
                    Login
                </button>

		<button
   		    id="authForgotButton"
    		    type="button"
		>
    		    Forgot Password?
		</button>

		<button
                    id="authSwitchButton"
                    type="button"
		>
                    Create Account
		</button>

                \<button

                    id="authBackButton"

                    type="button"

                >

                    Back

                \</button>

                \<p id="authMessage">\</p>

            \</div>

        `;

        document.body.appendChild(authScreen);

    }



    const authTitle =

        document.getElementById("authTitle");

    const authSubtitle =

        document.getElementById("authSubtitle");

    const usernameInput =

        document.getElementById("authUsername");

    const authEmail =
    
        document.getElementById("authEmail");

    const passwordInput =

        document.getElementById("authPassword");

    const otpInput =

    	document.getElementById("authOTP");

    const newPasswordInput =

    	document.getElementById("authNewPassword");

    const confirmPasswordInput =

    	document.getElementById("authConfirmPassword");

    const primaryButton =

        document.getElementById("authPrimaryButton");

    const switchButton =

        document.getElementById("authSwitchButton");

    const forgotButton =
        document.getElementById("authForgotButton");

    const backButton =

        document.getElementById("authBackButton");

    const authMessage =

        document.getElementById("authMessage");



    const roleName =

        selectedRole === "user"

            ? "User"

            : "Doctor";



    let isRegisterMode = false;



    function updateAuthMode() {

        authMessage.textContent = "";
        usernameInput.value = "";
        authEmail.value = "";
        passwordInput.value = "";

        if (isRegisterMode) {
	    
            authEmail.style.display = "block";

            authTitle.textContent =

                `Create ${roleName} Account`;

            authSubtitle.textContent =

                "Create your own username and password.";

            primaryButton.textContent =

                "Create Account";

            switchButton.textContent =

                "Already have an account? Login";

        }

        else {

            authEmail.style.display = "none";

            authTitle.textContent =

                `${roleName} Login`;

            authSubtitle.textContent =

                "Login to continue to your dashboard.";

            primaryButton.textContent =

                "Login";

            switchButton.textContent =

                "Create Account";

        }

    }



    updateAuthMode();
showScreen("authScreen");



    // ========================================================

    // LOGIN / REGISTER

    // ========================================================

    primaryButton.onclick =

        async function () {
 	    
	// ==================================================
        // FORGOT PASSWORD FLOW
        // ==================================================

        if (isForgotPasswordMode) {

            // ==================================================
            // STEP 1 - SEND OTP
            // ==================================================

            if (forgotPasswordStep === 1) {

                const username =
                    usernameInput.value.trim();

                const email =
                    authEmail.value.trim().toLowerCase();


                if (!username) {

                    authMessage.textContent =
                        "Please enter your username.";

                    return;
                }


                if (!email) {

                    authMessage.textContent =
                        "Please enter your registered email address.";

                    return;
                }


                primaryButton.disabled = true;

                authMessage.textContent =
                    "Sending OTP...";


                try {

                    const response =
                        await fetch(
                            `${API_BASE_URL}/forgot-password/request`,
                            {
                                method: "POST",

                                headers: {
                                    "Content-Type":
                                        "application/json"
                                },

                                body: JSON.stringify({
                                    username: username,
                                    email: email,
                                    role: selectedRole
                                })
                            }
                        );


                    const data =
                        await response.json();


                    if (!response.ok) {

                        let message =
                            "Unable to send OTP.";

                        if (
                            typeof data.detail ===
                            "string"
                        ) {
                            message = data.detail;
                        }

                        else if (
                            Array.isArray(data.detail)
                        ) {
                            message =
                                data.detail
                                    .map(item =>
                                        item.msg ||
                                        "Invalid request."
                                    )
                                    .join(", ");
                        }

                        throw new Error(message);
                    }


                    // Save details for Step 2
                    forgotUsername =
                        username;

                    forgotEmail =
                        email;


                    // Move to Step 2
                    forgotPasswordStep = 2;


                    usernameInput.style.display =
                        "none";

                    authEmail.style.display =
                        "none";

                    passwordInput.style.display =
                        "none";

                    otpInput.style.display =
                        "block";

                    newPasswordInput.style.display =
                        "block";

                    confirmPasswordInput.style.display =
                        "block";


                    authTitle.textContent =
                        "Reset Password";

                    authSubtitle.textContent =
                        "Enter the OTP sent to your registered email.";

                    primaryButton.textContent =
                        "Reset Password";

                    authMessage.textContent =
                        "OTP sent successfully. Check your email.";

                }

                catch (error) {

                    console.error(
                        "OTP request error:",
                        error
                    );

                    authMessage.textContent =
                        error.message ||
                        "Unable to send OTP.";
                }

                finally {

                    primaryButton.disabled =
                        false;
                }

                return;
            }


            // ==================================================
            // STEP 2 - RESET PASSWORD
            // ==================================================

            if (forgotPasswordStep === 2) {

                const otp =
                    otpInput.value.trim();

                const newPassword =
                    newPasswordInput.value;

                const confirmPassword =
                    confirmPasswordInput.value;


                if (!otp) {

                    authMessage.textContent =
                        "Please enter the OTP.";

                    return;
                }


                if (!/^\d{6}$/.test(otp)) {

                    authMessage.textContent =
                        "OTP must contain exactly 6 digits.";

                    return;
                }


                if (!newPassword) {

                    authMessage.textContent =
                        "Please enter a new password.";

                    return;
                }


                if (newPassword.length < 6) {

                    authMessage.textContent =
                        "New password must contain at least 6 characters.";

                    return;
                }


                if (!confirmPassword) {

                    authMessage.textContent =
                        "Please confirm your new password.";

                    return;
                }


                if (newPassword !== confirmPassword) {

                    authMessage.textContent =
                        "Passwords do not match.";

                    return;
                }


                primaryButton.disabled = true;

                authMessage.textContent =
                    "Resetting password...";


                try {

                    const response =
                        await fetch(
                            `${API_BASE_URL}/forgot-password/reset`,
                            {
                                method: "POST",

                                headers: {
                                    "Content-Type":
                                        "application/json"
                                },

                                body: JSON.stringify({

                                    username:
                                        forgotUsername,

                                    email:
                                        forgotEmail,

                                    role:
                                        selectedRole,

                                    otp:
                                        otp,

                                    new_password:
                                        newPassword
                                })
                            }
                        );


                    const data =
                        await response.json();


                    if (!response.ok) {

                        let message =
                            "Unable to reset password.";

                        if (
                            typeof data.detail ===
                            "string"
                        ) {
                            message = data.detail;
                        }

                        throw new Error(message);
                    }


                    // ==================================================
                    // RESET SUCCESSFUL
                    // ==================================================

                    const savedUsername =
                        forgotUsername;


                    isForgotPasswordMode =
                        false;

                    forgotPasswordStep =
                        0;

                    isRegisterMode =
                        false;


                    otpInput.value = "";
                    newPasswordInput.value = "";
                    confirmPasswordInput.value = "";


                    otpInput.style.display =
                        "none";

                    newPasswordInput.style.display =
                        "none";

                    confirmPasswordInput.style.display =
                        "none";

                    passwordInput.style.display = "block";
                    usernameInput.style.display = "block";
                    authEmail.style.display = "none";

                    switchButton.style.display = "block";
                    forgotButton.style.display = "block";
                    backButton.style.display = "none";


                    updateAuthMode();


                    usernameInput.value =
                        savedUsername;


                    authMessage.textContent =
                        "Password changed successfully. Please login with your new password.";

                    forgotUsername = "";
                    forgotEmail = "";

                }

                catch (error) {

                    console.error(
                        "Password reset error:",
                        error
                    );

                    authMessage.textContent =
                        error.message ||
                        "Unable to reset password.";
                }

                finally {

                    primaryButton.disabled =
                        false;

                    if (isForgotPasswordMode) {

                        primaryButton.textContent =
                            "Reset Password";
                    }
                }

                return;
            }
        }

        // ==================================================
        // EXISTING LOGIN / REGISTER CODE CONTINUES BELOW
        // ==================================================

            const username =

                usernameInput.value.trim();

            const password =

                passwordInput.value;



            if (!username) {

                authMessage.textContent =

                    "Please enter a username.";

                return;

            }



            if (!password) {

                authMessage.textContent =

                    "Please enter a password.";

                return;

            }



            if (

                isRegisterMode &&

                password.length < 6

            ) {

                authMessage.textContent =

                    "Password must contain at least 6 characters.";

                return;

            }

	    if (
               isRegisterMode &&
               !authEmail.value.trim()
            ) {
               authMessage.textContent =
                   "Please enter your email address.";
               return;
}

            primaryButton.disabled = true;

            authMessage.textContent =

                isRegisterMode

                    ? "Creating account..."

                    : "Logging in.";



            try {

                // ==================================================

                // REGISTER

                // ==================================================

                if (isRegisterMode) {

                    const response =

                        await fetch(

                            `${API_BASE_URL}/register`,

                            {

                                method: "POST",

                                headers: {

                                    "Content-Type":

                                        "application/json"

                                },

                                body:

                                    JSON.stringify({

                                        username:

                                            username,

                                        password:

                                            password,
  				        email:
           										      authEmail.value.trim(),

                                        role:

                                            selectedRole

                                    })

                            }

                        );



                    const data =

                        await response.json();



                    if (!response.ok) {

                        throw new Error(

                            data.detail ||

                            "Unable to create account."

                        );

                    }



                    isRegisterMode =

                        false;

                    authMessage.textContent =

                        "Account created successfully. You can now login.";

                    usernameInput.value =

                        username;

                    passwordInput.value =

                        "";

                    updateAuthMode();

                    usernameInput.value =

                        username;

                    return;

                }



                // ==================================================

                // LOGIN

                // ==================================================

                const response =

                    await fetch(

                        `${API_BASE_URL}/login`,

                        {

                            method: "POST",

                            headers: {

                                "Content-Type":

                                    "application/json"

                            },

                            body:

                                JSON.stringify({

                                    username:

                                        username,

                                    password:

                                        password

                                })

                        }

                    );



                const data =

                    await response.json();



                if (!response.ok) {

    let errorMessage =
        "Invalid username or password.";

    if (typeof data.detail === "string") {

        errorMessage =
            data.detail;

    }
    else if (Array.isArray(data.detail)) {

        errorMessage =
            data.detail
                .map(item =>
                    item.msg ||
                    "Invalid request."
                )
                .join(", ");

    }

    throw new Error(
        errorMessage
    );
}



                // ==================================================

                // ROLE CHECK

                // ==================================================

                if (

                    !data.user ||

                    data.user.role !== selectedRole

                ) {

                    throw new Error(

                        "This account belongs to a different role."

                    );

                }



                // ==================================================

                // TOKEN CHECK

                // ==================================================

                if (!data.token) {

                    throw new Error(

                        "Login failed because no session token was received."

                    );

                }



                // ==================================================

                // SAVE SESSION

                // ==================================================

                localStorage.setItem(

                    "dermaai_token",

                    data.token

                );

                localStorage.setItem(

                    "dermaai_username",

                    data.user.username

                );

                localStorage.setItem(

                    "dermaai_role",

                    data.user.role

                );

		localStorage.setItem(
    		"dermaai_user_id",
    		String(data.user.id)
		
		);

              
  // ==================================================

                // OPEN DASHBOARD

                // ==================================================

                if (

                    selectedRole ===

                    "user"

                ) {

                    showScreen(

                        "userScreen"

                    );

                }

                else {

                    showScreen(

                        "doctorScreen"

                    );

                }

		resetNotificationButtonState();
		restoreNotificationButtonState();

            }catch (error) {

                console.error(

                    "Authentication error:",

                    error

                );

                authMessage.textContent =

                    error.message ||

                    "Authentication failed.";

                passwordInput.value =

                    "";

            }

            finally {

                primaryButton.disabled =

                    false;

                primaryButton.textContent =

                    isRegisterMode

                        ? "Create Account"

                        : "Login";

            }

        };


  // ========================================================
    // ALLOW ENTER KEY TO LOGIN
    // ========================================================

    usernameInput.onkeydown =
        function (event) {

            if (event.key === "Enter" && 
		!primaryButton.disabled
		) {

                event.preventDefault();

                primaryButton.click();
            }
        };

    passwordInput.onkeydown =
        function (event) {

            if (event.key === "Enter" &&
		!primaryButton.disabled
		) {

                event.preventDefault();

                primaryButton.click();
            }
};

    // ========================================================

    // SWITCH LOGIN / REGISTER

    // ========================================================

    switchButton.onclick =

        function () {

            isRegisterMode =

                !isRegisterMode;

            updateAuthMode();

        };

// ========================================================
// FORGOT PASSWORD
// ========================================================

let isForgotPasswordMode = false;
let forgotPasswordStep = 0;
let forgotUsername = "";
let forgotEmail = "";

forgotButton.onclick =
    function () {

        isRegisterMode = false;

        isForgotPasswordMode = true;

        forgotPasswordStep = 1;


        // Clear old values

        usernameInput.value = "";

        authEmail.value = "";

        passwordInput.value = "";

        otpInput.value = "";

        newPasswordInput.value = "";

        confirmPasswordInput.value = "";


        // STEP 1:
        // SHOW USERNAME + EMAIL

        usernameInput.style.display =
            "block";

        authEmail.style.display =
            "block";

        passwordInput.style.display =
            "none";

        otpInput.style.display =
            "none";

        newPasswordInput.style.display =
            "none";

        confirmPasswordInput.style.display =
            "none";


        usernameInput.placeholder =
            "Username";

        authEmail.placeholder =
            "Registered email address";


        authTitle.textContent =
            "Forgot Password?";

        authSubtitle.textContent =
            "Enter your username and registered email address.";


        primaryButton.style.display =
            "block";

        primaryButton.textContent =
            "Send OTP";


        switchButton.style.display =
            "none";

        forgotButton.style.display =
            "none";

        backButton.style.display =
            "block";


        authMessage.textContent =
            "";
    };



    // ========================================================
// BACK
// ========================================================

backButton.onclick = function () {

    if (isForgotPasswordMode) {

        if (forgotPasswordStep === 2) {
            forgotPasswordStep = 1;

            otpInput.style.display = "none";
            newPasswordInput.style.display = "none";
            confirmPasswordInput.style.display = "none";

            usernameInput.style.display = "block";
            authEmail.style.display = "block";
            passwordInput.style.display = "none";

            usernameInput.value = forgotUsername;
            authEmail.value = forgotEmail;

            authTitle.textContent = "Forgot Password?";
            authSubtitle.textContent =
                "Enter your username and registered email address.";

            primaryButton.textContent = "Send OTP";
            authMessage.textContent = "";

            return;
        }

        isForgotPasswordMode = false;
        forgotPasswordStep = 0;
        forgotUsername = "";
        forgotEmail = "";

        usernameInput.style.display = "block";
        authEmail.style.display = "none";
        passwordInput.style.display = "block";

        otpInput.style.display = "none";
        newPasswordInput.style.display = "none";
        confirmPasswordInput.style.display = "none";

        primaryButton.style.display = "inline-block";
        switchButton.style.display = "inline-block";
        forgotButton.style.display = "inline-block";
        backButton.style.display = "none";

        updateAuthMode();
        authMessage.textContent = "";

        return;
    }

    stopCamera();
    authScreen.classList.remove("active");
    showScreen("welcomeScreen");
};
}


// ============================================================

// LOGOUT / GO HOME

// ============================================================

async function goHome() {

    stopCamera();

selectedFile = null;

window.latestAnalysisData = null;
window.reportAlreadySaved = false;

if (galleryInput) {
    galleryInput.value = "";
}

const cameraPreview = document.getElementById("cameraPreview");
if (cameraPreview) {
    cameraPreview.srcObject = null;
}

const imagePreview = document.getElementById("imagePreview");
if (imagePreview) {
    imagePreview.src = "";
    imagePreview.style.display = "none";
}

    
    if (galleryInput) {

        galleryInput.value = "";

    }



    if (previewSection) {

        previewSection.classList.add(

            "hidden"

        );

    }



    if (previewImage) {

        previewImage.removeAttribute(

            "src"

        );

    }



    if (uploadStatus) {

        uploadStatus.textContent = "";

    }



    const token =

        localStorage.getItem(

            "dermaai_token"

        );



    if (token) {

        try {

            await fetch(

                `${API_BASE_URL}/logout`,

                {

                    method: "POST",

                    headers: {

                        "Authorization":

                            `Bearer ${token}`

                    }

                }

            );

        }

        catch (error) {

            console.warn(

                "Backend logout request failed:",

                error

            );

        }

    }



    localStorage.removeItem(

        "dermaai_token"

    );

    localStorage.removeItem(

        "dermaai_username"

    );

    localStorage.removeItem(

        "dermaai_role"

    );

	localStorage.removeItem(
    "dermaai_user_id"
);


    selectedRole =

        null;



    showScreen(

        "welcomeScreen"

    );

}



// ============================================================

// CLEAR LOGIN AFTER SESSION EXPIRY

// ============================================================

function clearStoredLoginAndGoHome() {

    localStorage.removeItem(

        "dermaai_token"

    );

    localStorage.removeItem(

        "dermaai_username"

    );

    localStorage.removeItem(

        "dermaai_role"

    );

    selectedRole =

        null;

    showScreen(

        "welcomeScreen"

    );

}



// ============================================================

// GALLERY IMAGE

// ============================================================

function handleImage(input) {

    if (

        !input ||

        !input.files ||

        input.files.length === 0

    ) {

        return;

    }



    const file =

        input.files[0];



    if (

        !file.type.startsWith(

            "image/"

        )

    ) {

        alert(

            "Please select a valid image."

        );

        input.value =

            "";

        return;

    }



    selectedFile =

        file;



    previewImage.src =

        URL.createObjectURL(

            file

        );



    previewSection.classList.remove(

        "hidden"

    );



    uploadStatus.textContent =

        "Image selected successfully.";



    stopCamera();

}



// ============================================================

// LIVE CAMERA

// ============================================================

async function startLiveCamera() {

    console.log(

        "LIVE CAMERA BUTTON CLICKED"

    );



    if (

        !navigator.mediaDevices ||

        !navigator.mediaDevices.getUserMedia

    ) {

        alert(

            "Live camera is not supported by this browser."

        );

        return;

    }



    stopCamera();



    try {

        cameraStatus.textContent =

            "Requesting camera permission...";



        cameraStream =

            await navigator.mediaDevices.getUserMedia(

                {

                    video: {

                        width: {

                            ideal: 1280

                        },

                        height: {

                            ideal: 720

                        }

                    },

                    audio: false

                }

            );



        cameraVideo.srcObject =

            cameraStream;



        cameraSection.classList.remove(

            "hidden"

        );



        openCameraButton.style.display =

            "none";



        await cameraVideo.play();



        cameraStatus.textContent =

            "Camera ready. Position the lesion clearly and click Capture Photo.";

    }

    catch (error) {

        console.error(

            "CAMERA ERROR:",

            error

        );



        cameraStream =

            null;



        cameraStatus.textContent =

            "Unable to access the camera.";



        if (

            error.name ===

            "NotAllowedError"

        ) {

            alert(

                "Camera permission was denied.\n\n" +

                "Please allow camera access for 127.0.0.1 and try again."

            );

        }

        else if (

            error.name ===

            "NotFoundError"

        ) {

            alert(

                "No webcam was found on this computer."

            );

        }

        else if (

            error.name ===

            "NotReadableError"

        ) {

            alert(

                "The webcam is already being used by another application."

            );

        }

        else {

            alert(

                "Unable to access the camera.\n\n" +

                (

                    error.message ||

                    "Unknown camera error."

                )

            );

        }

    }

}



// ============================================================

// CAPTURE PHOTO

// ============================================================

function capturePhoto() {

    if (!cameraStream) {

        alert(

            "Camera is not active. Please open the camera first."

        );

        return;

    }



    if (

        !cameraVideo.videoWidth ||

        !cameraVideo.videoHeight

    ) {

        alert(

            "Camera is still starting. Please wait a moment."

        );

        return;

    }



    cameraCanvas.width =

        cameraVideo.videoWidth;

    cameraCanvas.height =

        cameraVideo.videoHeight;



    const context =

        cameraCanvas.getContext(

            "2d"

        );



    context.drawImage(

        cameraVideo,

        0,

        0,

        cameraCanvas.width,

        cameraCanvas.height

    );



    cameraCanvas.toBlob(

        function (blob) {

            if (!blob) {

                alert(

                    "Unable to capture the image."

                );

                return;

            }



            selectedFile =

                new File(

                    [blob],

                    `camera_capture\_${Date.now()}.jpg`,

                    {

                        type: "image/jpeg"

                    }

                );



            // ====================================================

            // STORE CAMERA IMAGE AS DATA URL

            // ====================================================

            const reader =

                new FileReader();

            reader.onload = function () {

                capturedImageDataUrl =

                    reader.result;



                // Show captured image in preview

                previewImage.src =

                    capturedImageDataUrl;



                previewSection.classList.remove(

                    "hidden"

                );



                uploadStatus.textContent =

                    "Camera photo captured successfully. Review the image and click Analyze Image.";



                stopCamera();

            };



            reader.readAsDataURL(

                blob

            );

        },

        "image/jpeg",

        0.95

    );

}



// ============================================================

// STOP CAMERA

// ============================================================

function stopCamera() {

    if (cameraStream) {

        cameraStream

            .getTracks()

            .forEach(

                track => {

                    track.stop();

                }

            );

        cameraStream =

            null;

    }



    if (cameraVideo) {

        cameraVideo.pause();

        cameraVideo.srcObject =

            null;

    }



    if (cameraSection) {

        cameraSection.classList.add(

            "hidden"

        );

    }



    if (openCameraButton) {

        openCameraButton.style.display =

            "";

    }



    if (cameraStatus) {

        cameraStatus.textContent =

            "Camera closed.";

    }

}



// ============================================================

// ANALYZE IMAGE

// ============================================================

async function analyzeImage() {

    window.latestAnalysisData = null;

window.reportAlreadySaved = false;





    if (!selectedFile) {

        alert(

            "Please capture an image or choose an image from the gallery first."

        );

        return;

    }

     // Keep the exact image submitted for this analysis

    window.lastSubmittedImageUrl =

        URL.createObjectURL(selectedFile);



    const token =

        localStorage.getItem(

            "dermaai_token"

        );



    if (!token) {

        alert(

            "Your session has expired. Please login again."

        );

        showScreen(

            "welcomeScreen"

        );

        return;

    }



    analyzeButton.disabled =

        true;

    analyzeButton.textContent =

        "Analyzing...";



    uploadStatus.textContent =

        "Uploading image and running AI analysis...";



    try {

        const formData =

            new FormData();



        formData.append(

            "file",

            selectedFile

        );

        console.log("FILE BEING ANALYZED:", {

            name: selectedFile?.name,

            type: selectedFile?.type,

            size: selectedFile?.size

        });



        const response =

            await fetch(

                `${API_BASE_URL}/analyze`,

                {

                    method: "POST",

                    headers: {

                        "Authorization":

                            `Bearer ${token}`

                    },

                    body:

                        formData

                }

            );



        if (

            response.status ===

            401

        ) {

            clearStoredLoginAndGoHome();

            throw new Error(

                "Your session has expired. Please login again."

            );

        }



        if (!response.ok) {

            let message =

                "Analysis failed.";



            try {

                const errorData =

                    await response.json();

                message =

                    errorData.detail ||

                    message;

            }

            catch (_) {

                // Ignore JSON parsing error

            }



            throw new Error(

                message

            );

        }



        const data =

            await response.json();

        console.log("BACKEND RESPONSE:", data);

        console.log("ANALYSIS STATUS:", data.analysis_status);

        console.log("SUITABILITY:", data.suitability);

        window.latestAnalysisData =

            data;



        console.log(

            "Backend analysis response:",

            data

        );



        displayResults(

            data

        );

    }

    catch (error) {

        console.error(

            "Analysis error:",

            error

        );



        uploadStatus.textContent =

            `Analysis failed: ${error.message}`;



        alert(

            `Unable to analyze the image.\n\n${error.message}`

        );



        if (

            error.message ===

            "Your session has expired. Please login again."

        ) {

            showScreen(

                "welcomeScreen"

            );

        }

    }

    finally {

        analyzeButton.disabled =

            false;

        analyzeButton.textContent =

            "Analyze Image";

    }

}



// ============================================================

// DISPLAY RESULTS

// ============================================================

function displayResults(data) {

    window.latestAnalysisData = data;
    window.reportAlreadySaved = false;

document.getElementById("saveReportButton").style.display = "inline-block";
document.getElementById("reportSavedMessage").style.display = "none";

    // ========================================================
    // SHOW RESULTS SCREEN
    // ========================================================

    showScreen(
        "resultsScreen"
    );



    // ========================================================

    // GET RESULT IMAGE ELEMENT

    // ========================================================

    const resultImage =

        document.getElementById(

            "resultImage"

        );
    document.querySelectorAll(".report-image-error").forEach(
        (errorElement) => {
            errorElement.style.display = "none";
        }
    );



    // ========================================================

    // CLEAR PREVIOUS RESULT IMAGE

    // ========================================================

    if (resultImage) {

        resultImage.removeAttribute(

            "src"

        );

        resultImage.style.display =

            "none";

        resultImage.style.visibility =

            "hidden";

    }



    // ========================================================

    // IMAGE SUITABILITY — CHECK THIS FIRST

    // ========================================================

    const isNotSuitable =

        data &&

        (

            data.analysis_status ===

                "not_suitable" ||

            data.suitability?.status ===

                "not_suitable" ||

            data.suitability?.suitable ===

                false

        );



    if (isNotSuitable) {

        // ----------------------------------------------------

        // SHOW THE ACTUAL SUBMITTED IMAGE

        // ----------------------------------------------------

        if (resultImage) {

            // Backend uploaded image

            if (

                data.image &&

                data.image.url

            ) {

                resultImage.src =

                    makeApiUrl(

                        data.image.url

                    );

            }

            // Camera image fallback

            else if (

                capturedImageDataUrl

            ) {

                resultImage.src =

                    capturedImageDataUrl;

            }

            // Gallery image fallback

            else if (

                selectedFile

            ) {

                resultImage.src =

                    URL.createObjectURL(

                        selectedFile

                    );

            }

            resultImage.alt =

                "Analyzed image";

            resultImage.style.display =

                "block";

            resultImage.style.visibility =

                "visible";

        }



        // ----------------------------------------------------

        // Store rejected result

        // ----------------------------------------------------

        window.latestAnalysisData =

            data;



        // ----------------------------------------------------

        // RISK

        // ----------------------------------------------------

        setText(

            "riskResult",

            "Not Available"

        );

        setText(

            "riskConfidence",

            "Not Available"

        );

        setHTML(

            "riskProbabilities",

            ""

        );



        // ----------------------------------------------------

        // LESION

        // ----------------------------------------------------

        setText(

            "lesionResult",

            "Not Available"

        );

        setText(

            "lesionConfidence",

            "Not Available"

        );

        setHTML(

            "topThree",

            ""

        );

        setHTML(

            "allProbabilities",

            ""

        );



        // ----------------------------------------------------

        // GRAD-CAM

        // ----------------------------------------------------

        hideImage(

            "heatmapImage"

        );

        hideImage(

            "overlayImage"

        );



        // ----------------------------------------------------

        // RECOMMENDATION

        // ----------------------------------------------------

        setText(

            "recommendation",

            data.message ||

            "Image not suitable for preliminary skin-lesion analysis. Please capture a clear, focused image of the relevant skin area."

        );



        // ----------------------------------------------------

        // DISCLAIMER

        // ----------------------------------------------------

        setText(

            "disclaimer",

            data.disclaimer ||

            defaultDisclaimer()

        );
        
        



        // ----------------------------------------------------

        // STOP HERE

        // ----------------------------------------------------

        return;

    }



    // ========================================================

    // ANALYZED IMAGE

    // ========================================================

    if (resultImage) {

        // Backend uploaded image

        if (

            data.image &&

            data.image.url

        ) {

            resultImage.src =

                makeApiUrl(

                    data.image.url

                );

        }

        else if (

            data.image_url

        ) {

            resultImage.src =

                makeApiUrl(

                    data.image_url

                );

        }

        else if (

            data.result_url

        ) {

            resultImage.src =

                makeApiUrl(

                    data.result_url

                );

        }

        else if (

            capturedImageDataUrl

        ) {

            resultImage.src =

                capturedImageDataUrl;

        }

        else if (

            selectedFile

        ) {

            resultImage.src =

                URL.createObjectURL(

                    selectedFile

                );

        }

        resultImage.alt =

            "Analyzed image";

        resultImage.style.display =

            "block";

        resultImage.style.visibility =

            "visible";

    }



    // ========================================================

    // RISK ANALYSIS

    // ========================================================

    const risk =

        data.risk_analysis;



    if (risk) {

        setText(

            "riskResult",

            risk.result ||

            "Not Available"

        );

        setText(

            "riskConfidence",

            formatPercentage(

                risk.confidence

            )

        );

        setHTML(

            "riskProbabilities",

            createProbabilityBars(

                risk.probabilities

            )

        );

    }

    else {

        setText(

            "riskResult",

            "Not Available"

        );

        setText(

            "riskConfidence",

            "Not Available"

        );

        setHTML(

            "riskProbabilities",

            ""

        );

    }



    // ========================================================

    // LESION ANALYSIS

    // ========================================================

    const lesion =

        data.lesion_analysis;



    if (lesion) {

        setText(

            "lesionResult",

            lesion.indication ||

            "Not Available"

        );

        setText(

            "lesionConfidence",

            formatPercentage(

                lesion.confidence

            )

        );

        setHTML(

            "topThree",

            createTopThree(

                lesion.top_3

            )

        );

        setHTML(

            "allProbabilities",

            createProbabilityBars(

                lesion.probabilities

            )

        );

    }

    else {

        setText(

            "lesionResult",

            "Not Available"

        );

        setText(

            "lesionConfidence",

            "Not Available"

        );

        setHTML(

            "topThree",

            ""

        );

        setHTML(

            "allProbabilities",

            ""

        );

    }



    // ========================================================

    // GRAD-CAM

    // ========================================================

    hideImage(

        "heatmapImage"

    );

    hideImage(

        "overlayImage"

    );



    const gradcam =

        data.explainability?.result;



    if (

        gradcam &&

        gradcam.status ===

            "success"

    ) {

        if (

            gradcam.heatmap

        ) {

            showImage(

                "heatmapImage",

                makeApiUrl(

                    gradcam.heatmap

                )

            );

        }



        if (

            gradcam.overlay

        ) {

            showImage(

                "overlayImage",

                makeApiUrl(

                    gradcam.overlay

                )

            );

        }

    }



    // ========================================================

    // RECOMMENDATION

    // ========================================================

    setText(

        "recommendation",

        data.recommendation ||

        "Please consult a qualified healthcare professional for appropriate evaluation."

    );



    // ========================================================
    // DISCLAIMER
    // ========================================================

    setText(
        "disclaimer",
        data.disclaimer ||
        defaultDisclaimer()
    );

    // ========================================================
    // CONNECT WITH DOCTOR
    // ========================================================

    const doctorCard =
        document.getElementById("doctorConnectionCard");

    const disclaimerElement =
        document.getElementById("disclaimer");

    if (
        doctorCard &&
        disclaimerElement
    ) {
        disclaimerElement.parentNode.insertBefore(
            doctorCard,
            disclaimerElement.nextSibling
        );

        doctorCard.style.display = "block";
    }

    }

async function connectWithDoctor() {

    const token =
        localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    try {

        const response =
            await fetch(
                `${API_BASE_URL}/doctors`,
                {
                    method: "GET",
                    headers: {
                        "Authorization":
                            `Bearer ${token}`
                    }
                }
            );

        if (!response.ok) {
            throw new Error("Unable to load doctors.");
        }

        const data =
            await response.json();

        const doctors =
            Array.isArray(data.doctors)
                ? data.doctors
                : [];

        if (doctors.length === 0) {
            alert("No doctors are currently available.");
            return;
        }

        const doctorList =
            doctors
                .map(
                    (doctor, index) =>
                        `${index + 1}. ${
                            doctor.name ||
                            doctor.username ||
                            "Doctor"
                        }`
                )
                .join("\n");

        const choice =
            prompt(
                "Select a doctor:\n\n" +
                doctorList +
                "\n\nEnter doctor number:"
            );

        if (choice === null) {
            return;
        }

        const index =
            Number(choice) - 1;

        if (
            !Number.isInteger(index) ||
            index < 0 ||
            index >= doctors.length
        ) {
            alert("Invalid doctor selection.");
            return;
        }

        const doctor =
            doctors[index];

        const message =
            prompt(
                "Message for doctor (optional):"
            ) || "";

        const requestResponse =
            await fetch(
                `${API_BASE_URL}/doctor-requests`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "Authorization":
                            `Bearer ${token}`
                    },

                    body: JSON.stringify({
    doctor_id: doctor.id,
    patient_message: message
})

                }
            );

        const result =
            await requestResponse.json();

        if (!requestResponse.ok) {
            throw new Error(
                result.detail ||
                "Unable to send doctor request."
            );
        }

        alert(
            "Doctor connection request sent successfully."
        );

    } catch (error) {

        console.error(
            "Doctor connection error:",
            error
        );

        alert(
            "Unable to connect with the doctor."
        );
    }
}
// ============================================================
// VIEW DOCTOR REQUESTS
// ============================================================

window.viewDoctorRequests = async function () {

    const token =
        localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    const requestsScreen =
        document.getElementById(
            "doctorRequestsScreen"
        );

    const requestsStatus =
        document.getElementById(
            "doctorRequestsStatus"
        );

    const requestsList =
        document.getElementById(
            "doctorRequestsList"
        );

    if (!requestsScreen || !requestsList) {
        alert(
            "Patient Requests screen is missing."
        );
        return;
    }

    showScreen(
        "doctorRequestsScreen"
    );

    requestsStatus.textContent =
        "Loading patient requests...";

    requestsList.innerHTML = "";

    try {

        const response =
            await fetch(
                `${API_BASE_URL}/doctor-requests`,
                {
                    method: "GET",
                    headers: {
                        "Authorization":
                            `Bearer ${token}`
                    }
                }
            );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                "Unable to load patient requests."
            );
        }

        const requests =
            Array.isArray(data.requests)
                ? data.requests
                : [];

        if (requests.length === 0) {

            requestsStatus.textContent =
                "No patient consultation requests found.";

            return;
        }

        requestsStatus.textContent =
            `${requests.length} patient request(s) found.`;

        requestsList.innerHTML =
            requests
                .map(
                    request => {

                        const patient =
                            request.patient_username ||
                            request.username ||
                            "User";

                        const status =
                            request.status ||
                            "pending";

                        const message =
                            request.patient_message ||
                            "No message provided.";

                        const note =
                            request.doctor_note ||
                            "";

                        return `
                            <div class="info-card doctor-request-card">

                                <h2>
                                    Patient: ${escapeHtml(patient)}
                                </h2>

                                <p>
                                    <strong>Status:</strong>
                                    ${escapeHtml(status)}
                                </p>

                                <p>
                                    <strong>Patient Message:</strong>
                                    ${escapeHtml(message)}
                                </p>

                                <label>
                                    Doctor Note
                                </label>

                                <textarea
                                    id="doctorNote_${request.id}"
                                    rows="4"
                                    placeholder="Enter your note..."
                                >${escapeHtml(note)}</textarea>

                                <div class="doctor-request-actions">

                                    <button
                                        type="button"
                                        onclick="updateDoctorRequest(
                                            ${request.id},
                                            'accepted'
                                        )">
                                        Accept
                                    </button>

                                    <button
                                        type="button"
                                        onclick="updateDoctorRequest(
                                            ${request.id},
                                            'rejected'
                                        )">
                                        Reject
                                    </button>

                                    <button
                                        type="button"
                                        onclick="updateDoctorRequest(
                                            ${request.id},
                                            'completed'
                                        )">
                                        Complete
                                    </button>

                                </div>

                            </div>
                        `;
                    }
                )
                .join("");

    }

    catch (error) {

        console.error(
            "Doctor requests error:",
            error
        );

        requestsStatus.textContent =
            `Unable to load patient requests: ${error.message}`;
    }
};

// ============================================================

// DOM HELPERS

// ============================================================

function setText(

    id,

    value

) {

    const element =

        document.getElementById(

            id

        );



    if (element) {

        element.textContent =

            value;

    }

}



function setHTML(

    id,

    value

) {

    const element =

        document.getElementById(

            id

        );



    if (element) {

        element.innerHTML =

            value || "";

    }

}



function showImage(

    id,

    url

) {

    const element =

        document.getElementById(

            id

        );



    if (!element) {

        return;

    }



    element.src =

        url;

    element.style.display =

        "";

}



function hideImage(

    id

) {

    const element =

        document.getElementById(

            id

        );



    if (!element) {

        return;

    }



    element.removeAttribute(

        "src"

    );

    element.style.display =

        "none";

}



// ============================================================

// API URL HELPER

// ============================================================

function makeApiUrl(

    value

) {

    if (!value) {

        return "";

    }



    const path =

        String(value)

            .trim()

            .replace(/\\/g, "/");



    if (!path) {

        return "";

    }



    // Absolute URL

    if (

        /^(https?:)?\/\//i.test(

            path

        )

    ) {

        return path;

    }



    // Data/blob URL

    if (

        path.startsWith(

            "data:"

        ) ||

        path.startsWith(

            "blob:"

        )

    ) {

        return path;

    }



    if (

        path.startsWith("/")

    ) {

        return (

            API_BASE_URL +

            path

        );

    }



    return (

        API_BASE_URL +

        "/" +

        path

    );

}



// ============================================================

// SAVED REPORT FILE URL HELPER

// ============================================================

function getReportFileUrl(filePath, defaultFolder) {
    if (!filePath) {
        return "";
    }

    let cleanPath = String(filePath)
        .trim()
        .replace(/\\/g, "/");

    if (!cleanPath) {
        return "";
    }

    // Absolute URL
    if (/^(https?:)?\/\//i.test(cleanPath)) {
        return cleanPath;
    }

    // Data/blob URL
    if (
        cleanPath.startsWith("data:") ||
        cleanPath.startsWith("blob:")
    ) {
        return cleanPath;
    }

    // Remove ./ and leading /
    cleanPath = cleanPath
        .replace(/^\.\//, "")
        .replace(/^\/+/, "");

    // Find the requested backend folder anywhere in the path.
    // Handles:
    // uploads/filename.webp
    // /uploads/filename.webp
    // C:/.../uploads/filename.webp
    const folderName = String(defaultFolder)
        .replace(/^\/+|\/+$/g, "");

    const folderMarker = `${folderName.toLowerCase()}/`;
    const lowerPath = cleanPath.toLowerCase();

    const folderIndex = lowerPath.lastIndexOf(folderMarker);

    if (folderIndex !== -1) {
        const filenamePart = cleanPath.substring(
            folderIndex + folderMarker.length
        );

        if (filenamePart) {
            return (
                `${API_BASE_URL}/${folderName}/` +
                filenamePart
                    .split("/")
                    .map(encodeURIComponent)
                    .join("/")
            );
        }
    }

    // Otherwise use only the filename.
    const filename = cleanPath.split("/").pop();

    if (!filename) {
        return "";
    }

    return (
        `${API_BASE_URL}/${folderName}/` +
        encodeURIComponent(filename)
    );
}

// ============================================================

// FORMAT PERCENTAGE

// ============================================================

function formatPercentage(

    value

) {

    if (

        value === undefined ||

        value === null ||

        Number.isNaN(

            Number(value)

        )

    ) {

        return "Not available";

    }



    return (

        Number(value).toFixed(2) +

        "%"

    );

}



// ============================================================

// PROBABILITY BARS

// ============================================================

function createProbabilityBars(
    probabilities
) {

    if (!probabilities) {
        return "";
    }

    return Object.entries(
        probabilities
    )
        .map(
            ([label, value]) => {

                const percentage =
                    Number(value) ||
                    0;

                const width =
                    Math.min(
                        Math.max(
                            percentage,
                            0
                        ),
                        100
                    );

                return `
                    <div class="probability-item">
                        <div class="probability-header">
                            <span>${label}</span>
                            <strong>${percentage.toFixed(2)}%</strong>
                        </div>
                        <div class="probability-bar"><div class="probability-fill" style="width:${width}%;height:100%;display:block;background:linear-gradient(90deg,#e9d3b5,#e9bfc6);border-radius:10px;"></div></div>
                    </div>
                `;
            }
        )
        .join("");
}



// ============================================================

// TOP THREE

// ============================================================

function createTopThree(

    topThreeData

) {

    if (

        !Array.isArray(

            topThreeData

        )

    ) {

        return "";

    }



    return topThreeData

        .map(

            (item, index) => {

                const label =

                    item.class ||

                    item.label ||

                    item.class_name ||

                    item.name ||

                    "Unknown";



                const probability =

                    item.probability ??

                    item.confidence ??

                    item.score ??

                    0;



                return `

                    \<div class="top-three-item">

                        \<span>

                            ${index + 1}.

                            ${escapeHtml(

                                label

                            )}

                        \</span>

                        \<strong>

                            ${formatPercentage(

                                probability

                            )}

                        \</strong>

                    \</div>

                `;

            }

        )

        .join("");

}



// ============================================================

// HTML ESCAPING

// ============================================================

function escapeHtml(

    value

) {

    return String(

        value ?? ""

    )

        .replace(

            /&/g,

            "&amp;"

        )

        .replace(

            /\</g,

            "&lt;"

        )

        .replace(

            />/g,

            "&gt;"

        )

        .replace(

            /"/g,

            "&quot;"

        )

        .replace(

            /'/g,

            "&#039;"

        );

}



// ============================================================

// DEFAULT DISCLAIMER

// ============================================================

function defaultDisclaimer() {

    return (

        "This AI-generated result is intended for preliminary screening support only. " +

        "It is NOT a medical diagnosis and should not replace evaluation by a qualified healthcare professional."

    );

}



// ============================================================

// SAVE CURRENT REPORT

// ============================================================

async function saveCurrentReport() {

    if (window.reportAlreadySaved) {
    return;
    }

    if (!window.latestAnalysisData) {

        alert(

            "No analysis result is available to save."

        );

        return;

    }



    const token =

        localStorage.getItem(

            "dermaai_token"

        );



    if (!token) {

        alert(

            "Please login again."

        );

        return;

    }



    const data =

        window.latestAnalysisData;



    // ========================================================

    // IMPORTANT IMAGE FIX

    // ========================================================

    //

    // Use the actual server-side path returned by FastAPI.

    // Do NOT rely only on original_filename.

    //

    // The backend may return any of these:

    //

    // data.image_url

    // data.image.url

    // data.image.path

    // data.image.file_path

    // data.image.filename

    // data.image.original_filename

    //

    // The first available value is used.

    // ========================================================

    const imagePath =

        data.image_url ||

        data.image?.url ||

        data.image?.path ||

        data.image?.file_path ||

        data.image?.filename ||

        data.image?.original_filename ||

        null;
const riskCategory =
    getSavedReportRiskCategory({
        risk_label:
            data.risk_analysis?.result,

        higher_risk_probability:
            data.risk_analysis?.probabilities?.[
                "Higher-risk / concerning"
            ],

        lower_risk_probability:
            data.risk_analysis?.probabilities?.[
                "Lower-risk / less concerning"
            ]
    });
    const report = {

        image_path:

            imagePath,

        risk_label:

            data.risk_analysis?.result ||

            null,

        risk_confidence:

            data.risk_analysis?.confidence ??

            null,
        higher_risk_probability:
            data.risk_analysis?.probabilities?.[
                "Higher-risk / concerning"
            ] ?? null,

        lower_risk_probability:
            data.risk_analysis?.probabilities?.[
                "Lower-risk / less concerning"
            ] ?? null,
             risk_category:
        riskCategory,

        lesion_label:

            data.lesion_analysis?.indication ||

            null,

        lesion_confidence:

            data.lesion_analysis?.confidence ??

            null,

        recommendation:

            data.recommendation ||

            null,

        gradcam_path:

            data.explainability?.result?.overlay ||

            null,

        disclaimer:

            data.disclaimer ||

            defaultDisclaimer()

    };



    console.log(

        "Saving report:",

        report

    );



    try {

        const response =

            await fetch(

                `${API_BASE_URL}/reports`,

                {

                    method: "POST",

                    headers: {

                        "Content-Type":

                            "application/json",

                        "Authorization":

                            `Bearer ${token}`

                    },

                    body:

                        JSON.stringify(

                            report

                        )

                }

            );



        const result =

            await response.json();



        if (

            response.status ===

            401

        ) {

            clearStoredLoginAndGoHome();

            throw new Error(

                "Your session has expired. Please login again."

            );

        }



        if (!response.ok) {

            throw new Error(

                result.detail ||

                "Could not save report."

            );

        }



        window.reportAlreadySaved = true;
window.reportAlreadySaved = true;
window.latestSavedReportId = result.report_id || result.id;

document.getElementById("saveReportButton").style.display = "none";
document.getElementById("reportSavedMessage").style.display = "block";

document.getElementById("saveReportButton").style.display = "none";

document.getElementById("reportSavedMessage").style.display = "block";

    }

    catch (error) {

        console.error(

            "Save report error:",

            error

        );



        alert(

            `Failed to save report: ${error.message}`

        );

    }

}



// ============================================================

// VIEW SAVED REPORTS

// ============================================================

async function viewReports() {

    console.log(

        "Opening saved reports..."

    );



    const token =

        localStorage.getItem(

            "dermaai_token"

        );



    if (!token) {

        alert(

            "Please login again."

        );

        showScreen(

            "welcomeScreen"

        );

        return;

    }



    const reportsScreen =

        document.getElementById(

            "reportsScreen"

        );



    const reportsStatus =

        document.getElementById(

            "reportsStatus"

        );
    const reportsList =
        document.getElementById(
            "reportsList"
        );



    



    if (!reportsScreen) {

        console.error(

            "reportsScreen was not found in index.html"

        );

        alert(

            "Reports screen is missing from the page."

        );

        return;

    }



    showScreen(

        "reportsScreen"

    );



    if (reportsStatus) {

        reportsStatus.textContent =

            "Loading reports...";

    }



    



    try {

        const response =

            await fetch(

                `${API_BASE_URL}/reports`,

                {

                    method: "GET",

                    headers: {

                        "Authorization":

                            `Bearer ${token}`

                    }

                }

            );



        if (

            response.status ===

            401

        ) {

            clearStoredLoginAndGoHome();

            alert(

                "Your session has expired. Please login again."

            );

            return;

        }



        if (!response.ok) {

            let message =

                "Unable to load reports.";



            try {

                const errorData =

                    await response.json();

                message =

                    errorData.detail ||

                    message;

            }

            catch (_) {

                // Ignore JSON parsing error

            }



            throw new Error(

                message

            );

        }



        const data =

            await response.json();



        const reports =

            Array.isArray(

                data.reports

            )

                ? data.reports

                : [];
                savedReports = reports;
                renderSavedReports();



        console.log(

            "Reports response:",

            data

        );
async function viewReports() {
    // existing viewReports code
}


// PUT openAIAnalysis HERE

async function openAIAnalysis() {
    // code I gave you
}


// other existing functions


        // ======================================================

        // DEBUG IMAGE URLS

        // ======================================================

        reports.forEach(

            (report, index) => {

                console.log(

                    `Report ${index + 1} image_path:`,

                    report.image_path

                );

                console.log(

                    `Report ${index + 1} image URL:`,

                    getReportFileUrl(

                        report.image_path,

                        "uploads"

                    )

                );

                console.log(

                    `Report ${index + 1} Grad-CAM URL:`,

                    getReportFileUrl(

                        report.gradcam_path,

                        "results"

                    )

                );

            }

        );



        // ======================================================

        // NO REPORTS

        // ======================================================

        if (

            reports.length ===

            0

        ) {

            if (reportsStatus) {

                reportsStatus.textContent =

                    selectedRole ===

                    "doctor"

                        ? "No patient reports have been saved yet."

                        : "You have no saved reports yet.";

            }



            return;

        }



       if (reportsStatus) {

            reportsStatus.textContent =
                selectedRole ===
                "doctor"

                    ? `${savedReports.length} patient report(s) found.`

                    : `${savedReports.length} saved report(s) found.`;
        }



       renderSavedReports();

    }

    catch (error) {

        console.error(

            "Load reports error:",

            error

        );



        if (reportsStatus) {

            reportsStatus.textContent =

                `Failed to load reports: ${error.message}`;

        }



        if (reportsList) {

            reportsList.innerHTML = `

                \<div class="info-card">

                    Unable to load reports.

                    \<br>

                    Please try again.

                \</div>

            `;

        }

    }

}
function getSavedReportRiskCategory(report) {

    const riskLabel =
        String(
            report?.risk_label || ""
        )
            .trim()
            .toLowerCase();

    const higherRaw =
        report?.higher_risk_probability;

    const lowerRaw =
        report?.lower_risk_probability;

    const higher =
        Number(higherRaw);

    const lower =
        Number(lowerRaw);

    // Use probability values when both exist.
    if (
        higherRaw !== null &&
        higherRaw !== undefined &&
        higherRaw !== "" &&
        lowerRaw !== null &&
        lowerRaw !== undefined &&
        lowerRaw !== "" &&
        Number.isFinite(higher) &&
        Number.isFinite(lower)
    ) {

        const difference =
            Math.abs(
                higher - lower
            );

        if (difference <= 20) {
            return "borderline";
        }

        if (higher > lower) {
            return "higher";
        }

        return "lower";
    }

    // Fallback for older saved reports.
    if (
        riskLabel.includes(
            "higher-risk"
        ) ||
        riskLabel.includes(
            "higher"
        )
    ) {
        return "higher";
    }

    if (
        riskLabel.includes(
            "lower-risk"
        ) ||
        riskLabel.includes(
            "lower"
        )
    ) {
        return "lower";
    }

    return "";
}
function renderSavedReports() {

    const reportsList =
        document.getElementById(
            "reportsList"
        );

    const searchInput =
        document.getElementById(
            "reportSearchInput"
        );

    const filterSelect =
        document.getElementById(
            "reportFilterSelect"
        );

    if (!reportsList) {
        return;
    }

    const searchTerm =
        String(
            searchInput?.value || ""
        )
            .trim()
            .toLowerCase();

    const selectedFilter =
        filterSelect?.value || "all";

    console.log(
        "Saved Reports filter:",
        selectedFilter
    );

    const filteredReports =
        savedReports.filter(
            report => {

                const searchableText =
                    [
                        report.username,
                        report.risk_label,
                        report.lesion_label,
                        report.recommendation
                    ]
                        .filter(Boolean)
                        .join(" ")
                        .toLowerCase();

                const matchesSearch =
                    !searchTerm ||
                    searchableText.includes(
                        searchTerm
                    );

                const category =
                    getSavedReportRiskCategory(
                        report
                    );

                console.log(
                    "Report category:",
                    report.id,
                    category
                );

                const matchesFilter =
                    selectedFilter === "all" ||
                    category === selectedFilter;

                return (
                    matchesSearch &&
                    matchesFilter
                );
            }
        );

    console.log(
        "Filtered report count:",
        filteredReports.length
    );

    reportsList.innerHTML =
        filteredReports.length
            ? filteredReports
                .map(
                    report =>
                        createReportCard(
                            report
                        )
                )
                .join("")
            : `
                <div class="info-card">
                    No reports match the selected filter.
                </div>
            `;
}
if (reportSearchInput) {

    reportSearchInput.addEventListener(
        "input",
        renderSavedReports
    );
}

const reportFilterSelectElement =
    document.getElementById(
        "reportFilterSelect"
    );

if (reportFilterSelectElement) {

    reportFilterSelectElement.addEventListener(
        "change",
        renderSavedReports
    );

}





// ============================================================

// CREATE REPORT CARD

// ============================================================

function createReportCard(

    report

) {

    const createdAt =

        formatReportDate(

            report.created_at

        );



    const riskConfidence =

        formatPercentage(

            report.risk_confidence

        );



    const lesionConfidence =

        formatPercentage(

            report.lesion_confidence

        );



    const username =

        report.username ||

        "User";



    const riskLabel =

        report.risk_label ||

        "Not available";



    const lesionLabel =

        report.lesion_label ||

        "Not available";



    const recommendation =

        report.recommendation ||

        "No recommendation available.";



    const disclaimer =

        report.disclaimer ||

        defaultDisclaimer();



    // ========================================================

    // ANALYZED IMAGE URL

    // ========================================================

    const imageUrl =

        getReportFileUrl(

            report.image_path,

            "uploads"

        );



    // ========================================================

    // GRAD-CAM URL

    // ========================================================

    const gradcamUrl =

        getReportFileUrl(

            report.gradcam_path,

            "results"

        );



    console.log(

        "Creating report card:",

        {

            id:

                report.id,

            image_path:

                report.image_path,

            imageUrl:

                imageUrl,

            gradcam_path:

                report.gradcam_path,

            gradcamUrl:

                gradcamUrl

        }

    );



    // ========================================================

    // DOCTOR PATIENT INFORMATION

    // ========================================================

    const patientSection =

        selectedRole ===

        "doctor"

            ? `

                \<div class="report-detail">

                    \<span>

                        Patient/User

                    \</span>

                    \<strong>

                        ${escapeHtml(

                            username

                        )}

                    \</strong>

                \</div>

            `

            : "";



    return `

        \<article

            class="info-card report-card"

        >

            \<div

                class="report-card-header"

            >

                \<div>

                    \<h2>

                        Preliminary Screening Report

                    \</h2>

                    \<p>

                        ${escapeHtml(

                            createdAt

                        )}

                    \</p>

                \</div>

            \</div>



            ${patientSection}



            \<!-- =================================================

                 ANALYZED IMAGE

                 ================================================= -->

            ${

                imageUrl

                    ? `

                        \<div

                            class="report-image-section"

                        >

                            \<h3>

                                Analyzed Image

                            \</h3>

                            \<img

                                src="${imageUrl}"

                                alt="Analyzed skin lesion image"

                                class="report-image"

                               onerror="
                                    this.style.display='none';
                                    this.nextElementSibling.textContent='';
                                "

                            >

                            \<p

                                class="report-image-error"

                            >\</p>

                        \</div>

                    `

                    : `

                        \<div

                            class="report-image-section"

                        >

                            \<h3>

                                Analyzed Image

                            \</h3>

                            \<p

                                class="report-image-error"

                            >

                                No saved image path was returned by the backend.

                            \</p>

                        \</div>

                    `

            }



            \<!-- =================================================

                 RESULT DETAILS

                 ================================================= -->

           <div class="report-details-grid"><div class="report-detail"><span>Risk indication</span><strong>${escapeHtml(riskLabel)}</strong></div><div class="report-detail"><span>Risk confidence</span><strong>${riskConfidence}</strong></div><div class="report-detail"><span>Lesion indication</span><strong>${escapeHtml(lesionLabel)}</strong></div><div class="report-detail"><span>Lesion confidence</span><strong>${lesionConfidence}</strong></div></div>



            \<!-- =================================================

                 GRAD-CAM

                 ================================================= -->

            ${

                gradcamUrl

                    ? `

                        \<div

                            class="report-image-section"

                        >

                            \<h3>

                                Grad-CAM Explanation

                            \</h3>

                            \<img

                                src="${gradcamUrl}"

                                alt="Grad-CAM explanation overlay"

                                class="report-image"

                                onerror="

                                    this.style.display='none';

                                    this.nextElementSibling.textContent='Grad-CAM image could not be loaded.';

                                "

                            >

                            \<p

                                class="report-image-error"

                            >\</p>

                        \</div>

                    `

                    : ""

            }



            \<!-- =================================================

                 RECOMMENDATION

                 ================================================= -->

            \<div

                class="report-detail report-recommendation"

            >

                \<span>

                    Recommendation

                \</span>

                \<p>

                    ${escapeHtml(

                        recommendation

                    )}

                \</p>

            \</div>



            \<!-- =================================================

                 DISCLAIMER

                 ================================================= -->

            \<div

                class="report-disclaimer"

            >

                \<strong>

                    Disclaimer

                \</strong>

                \<p>

                    ${escapeHtml(

                        disclaimer

                    )}

                \</p>

            \</div>
<div class="report-actions">

    ${selectedRole !== "doctor" ? `
        <button
            type="button"
            class="report-action-button"
            onclick="deleteSavedReport(${Number(report.id) || 0})"
        >
            Delete Report
        </button>
    ` : ""}

    <button
        type="button"
        class="report-action-button"
        onclick="printSavedReport(this.closest('.report-card'))"
    >
        Print / Save as PDF
    </button>

</div>
           

        \</article>

    `;

}

// ============================================================
// DELETE SAVED REPORT
// ============================================================

async function deleteSavedReport(reportId) {

    const confirmed = confirm(
        "Are you sure you want to delete this report?"
    );

    if (!confirmed) return;

    const token = localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    try {

        const response = await fetch(
            `${API_BASE_URL}/reports/${reportId}`,
            {
                method: "DELETE",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        const data = await response.json();

        if (response.status === 401) {
            clearStoredLoginAndGoHome();
            return;
        }

        if (!response.ok) {
            throw new Error(data.detail || "Unable to delete report.");
        }

        alert("Report deleted successfully!");

        await viewReports();

    } catch (error) {

        console.error("Delete report error:", error);
        alert(error.message || "Unable to delete report.");

    }
}

// ============================================================
// PRINT ONLY SELECTED SAVED REPORT
// ============================================================

function printSavedReport(reportCard) {

    if (!reportCard) {
        console.error(
            "No saved report was selected for printing."
        );

        return;
    }

    document
        .querySelectorAll(".report-card")
        .forEach(card => {
            card.classList.remove(
                "print-target"
            );
        });

    reportCard.classList.add(
        "print-target"
    );

    document.body.classList.add(
        "printing-saved-report"
    );

    window.addEventListener(
        "afterprint",
        function handleAfterPrint() {

            reportCard.classList.remove(
                "print-target"
            );

            document.body.classList.remove(
                "printing-saved-report"
            );

            window.removeEventListener(
                "afterprint",
                handleAfterPrint
            );

        }
    );

    window.print();
}



// ============================================================

// FORMAT REPORT DATE

// ============================================================

function formatReportDate(

    value

) {

    if (!value) {

        return "Date unavailable";

    }



    const date =

        new Date(

            value

        );



    if (

        Number.isNaN(

            date.getTime()

        )

    ) {

        return String(

            value

        );

    }



    return date.toLocaleString(

        "en-IN",

        {

            dateStyle:

                "medium",

            timeStyle:

                "short"

        }

    );

}



// ============================================================

// BACK FROM REPORTS

// ============================================================

function showDashboardFromReports() {

    stopCamera();



    const role =

        localStorage.getItem(

            "dermaai_role"

        );



    if (

        role ===

        "doctor"

    ) {

        selectedRole =

            "doctor";

        showScreen(

            "doctorScreen"

        );

    }

    else if (

        role ===

        "user"

    ) {

        selectedRole =

            "user";

        showScreen(

            "userScreen"

        );

    }

    else {

        selectedRole =

            null;

        showScreen(

            "welcomeScreen"

        );

    }

}



// ============================================================

// EVENT LISTENERS

// ============================================================

if (openCameraButton) {

    openCameraButton.addEventListener(

        "click",

        startLiveCamera

    );

}



if (captureButton) {

    captureButton.addEventListener(

        "click",

        capturePhoto

    );

}



if (closeCameraButton) {

    closeCameraButton.addEventListener(

        "click",

        stopCamera

    );

}



if (galleryInput) {

    galleryInput.addEventListener(

        "change",

        function () {

            handleImage(

                this

            );

        }

    );

}



if (analyzeButton) {

    analyzeButton.addEventListener(

        "click",

        analyzeImage

    );

}



// ============================================================

// STARTUP LOG

// ============================================================

console.log(

    "DermaAI frontend loaded successfully."

);

console.log(

    "Authentication initialized."

);

console.log(

    "Live camera initialized."

);

console.log(

    "AI analysis initialized."

);

console.log(

    "Saved reports initialized."

);


if (reportSearchInput) {

    reportSearchInput.addEventListener(
        "input",
        renderSavedReports
    );
}

// ============================================================
// DOCTOR — PATIENT REQUESTS
// ============================================================


// ============================================================
// DOCTOR — PATIENT REQUESTS
// ============================================================

window.doctorPatientGroups = [];
window.selectedDoctorPatientKey = null;

window.viewDoctorRequests = async function (selectedKey = null) {

    const token = localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    const requestsStatus = document.getElementById("doctorRequestsStatus");
    const requestsList = document.getElementById("doctorRequestsList");

    if (!requestsList || !requestsStatus) {
        alert("Patient Requests screen is missing.");
        return;
    }

    showScreen("doctorRequestsScreen");
    requestsStatus.textContent = "Loading patient requests...";
    requestsList.innerHTML = "";

    try {
        const response = await fetch(`${API_BASE_URL}/doctor-requests`, {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to load patient requests.");
        }

        const requests = Array.isArray(data.requests) ? data.requests : [];

        if (requests.length === 0) {
            requestsStatus.textContent = "No patient consultation requests found.";
            return;
        }

        const groups = new Map();

        requests.forEach(request => {
            const patient =
                request.patient_username ||
                request.username ||
                "User";

            const key = String(request.patient_id ?? patient);

            if (!groups.has(key)) {
                groups.set(key, {
                    key: key,
                    patient: patient,
                    requests: []
                });
            }

            groups.get(key).requests.push(request);
        });

        window.doctorPatientGroups = Array.from(groups.values());

        requestsStatus.textContent =
            `${window.doctorPatientGroups.length} patient(s) found. Select a patient below.`;

        const selectedGroup = window.doctorPatientGroups.find(
            group => group.key === selectedKey
        );

        window.selectedDoctorPatientKey =
            selectedGroup
                ? selectedKey
                : window.doctorPatientGroups[0].key;

        requestsList.innerHTML = `
            <div class="info-card">
                <h2>Patient List</h2>
                <p>Select a patient to view their messages and requests.</p>

                <div class="doctor-patient-list">
                    ${window.doctorPatientGroups.map((group, index) => `
                        <button
                            type="button"
                            class="quick-action"
                            onclick="showDoctorPatientRequests(${index})">
                            👤 ${escapeHtml(group.patient)}
                            (${group.requests.length})
                        </button>
                    `).join("")}
                </div>
            </div>

            <div id="selectedDoctorPatientRequests"></div>
        `;

        const selectedIndex = window.doctorPatientGroups.findIndex(
            group => group.key === window.selectedDoctorPatientKey
        );

        window.showDoctorPatientRequests(selectedIndex);

    } catch (error) {
        console.error("Doctor requests error:", error);
        requestsStatus.textContent =
            `Unable to load patient requests: ${error.message}`;
    }
};


// ============================================================
// DISPLAY SELECTED PATIENT REQUESTS
// ============================================================

window.showDoctorPatientRequests = function (index) {

    const group = window.doctorPatientGroups[index];

    if (!group) return;

    window.selectedDoctorPatientKey = group.key;

    const details = document.getElementById(
        "selectedDoctorPatientRequests"
    );

    if (!details) return;

    details.innerHTML = `
        <div class="hero-card">
            <h2>Patient: ${escapeHtml(group.patient)}</h2>
            <p>${group.requests.length} consultation request(s)</p>
        </div>

        ${group.requests.map(request => {

            const status = (request.status || "pending").toLowerCase();
            const message = request.patient_message || "No message provided.";
            const note = request.doctor_note || "";

            return `
                <div class="info-card doctor-request-card">

                    <h3>Consultation Request</h3>

                    <p><strong>Status:</strong> ${escapeHtml(status)}</p>

                    <p>
                        <strong>Patient Message:</strong><br>
                        ${escapeHtml(message)}
                    </p>

                    <label>Doctor Note</label>

                    <textarea
                        id="doctorNote_${request.id}"
                        rows="4"
                        placeholder="Enter your note...">${escapeHtml(note)}</textarea>

                    <div class="doctor-request-actions">

                        ${
                            status === "pending"
                            ? `
                                <button type="button"
                                    onclick="updateDoctorRequest(${request.id}, 'accepted')">
                                    Accept
                                </button>

                                <button type="button"
                                    onclick="updateDoctorRequest(${request.id}, 'rejected')">
                                    Reject
                                </button>
                            `
                            : ""
                        }

                        ${
                            status === "accepted"
                            ? `
                                <button type="button"
                                    onclick="updateDoctorRequest(${request.id}, 'completed')">
                                    Complete
                                </button>
                            `
                            : ""
                        }

                    </div>

                </div>
            `;
        }).join("")}
    `;
};


// ============================================================
// UPDATE PATIENT REQUEST
// ============================================================

window.updateDoctorRequest = async function (requestId, status) {

    const token = localStorage.getItem("dermaai_token");

    const noteElement = document.getElementById(
        `doctorNote_${requestId}`
    );

    const doctorNote = noteElement ? noteElement.value.trim() : "";

    try {
        const response = await fetch(
            `${API_BASE_URL}/doctor-requests/${requestId}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    status: status,
                    doctor_note: doctorNote
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to update request.");
        }

        alert("Patient request updated successfully.");

        await window.viewDoctorRequests(
            window.selectedDoctorPatientKey
        );

    } catch (error) {
        console.error("Update request error:", error);
        alert(`Unable to update request: ${error.message}`);
    }
};           
             
// ============================================================
// DOCTOR — AI ANALYSIS
// ============================================================

// ============================================================
// DOCTOR — AI ANALYSIS
// ============================================================

window.openAIAnalysis = async function () {

    console.log("Opening AI Analysis...");

    const token = localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        showScreen("welcomeScreen");
        return;
    }

    try {

        const response = await fetch(
            `${API_BASE_URL}/reports`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (response.status === 401) {
            clearStoredLoginAndGoHome();
            alert("Your session has expired. Please login again.");
            return;
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to load AI analysis."
            );
        }

        const reports = Array.isArray(data.reports)
            ? data.reports
            : [];

        // Load doctor requests separately.
        // If this fails, AI Analysis should still work.
        let doctorRequests = [];

        try {

            const requestResponse = await fetch(
                `${API_BASE_URL}/doctor-requests`,
                {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            if (requestResponse.ok) {

                const requestData =
                    await requestResponse.json();

                doctorRequests = Array.isArray(requestData)
                    ? requestData
                    : Array.isArray(requestData.requests)
                        ? requestData.requests
                        : [];

            }

        } catch (requestError) {

            console.warn(
                "Doctor notes could not be loaded:",
                requestError
            );

        }

        // Create screen once
        let screen = document.getElementById(
            "aiAnalysisScreen"
        );

        if (!screen) {

            screen = document.createElement("section");

            screen.id = "aiAnalysisScreen";
            screen.className = "screen";

            screen.innerHTML = `
                <header class="topbar">

                    <div>
                        <h2>DermaAI</h2>
                        <span>AI Analysis</span>
                    </div>

                    <button
                        class="logout-button"
                        type="button"
                        onclick="showScreen('doctorScreen')">
                        Back
                    </button>

                </header>

                <main class="results-container">

                    <div class="hero-card">
                        <h1>AI Analysis</h1>
                        <p>
                            Review patient reports, preliminary
                            AI results and doctor's observations.
                        </p>
                    </div>

                    <div id="aiAnalysisList"></div>

                </main>
            `;

            document.body.appendChild(screen);
        }

        const list = document.getElementById(
            "aiAnalysisList"
        );

        if (!reports.length) {

            list.innerHTML = `
                <div class="info-card">
                    <h3>No Reports Available</h3>
                    <p>
                        There are currently no patient reports
                        available for AI analysis.
                    </p>
                </div>
            `;

            showScreen("aiAnalysisScreen");
            return;
        }

        // Confidence formatter
        function formatConfidence(value) {

            if (value === null || value === undefined ||
                value === "") {
                return "Not available";
            }

            const number = Number(value);

            if (!Number.isFinite(number)) {
                return "Not available";
            }

            return (
                number <= 1 ? number * 100 : number
            ).toFixed(2) + "%";
        }

        // Date formatter
        function formatDate(value) {

            if (!value) return "Date not available";

            const date = new Date(value);

            return Number.isNaN(date.getTime())
                ? "Date not available"
                : date.toLocaleString();
        }

        list.innerHTML = reports.map((report, index) => {

            const cardId = `aiReport${index}`;

            const username = escapeHtml(
                String(report.username || "Patient")
            );

            const riskLabel = escapeHtml(
                String(report.risk_label || "Not available")
            );

            const lesionLabel = escapeHtml(
                String(report.lesion_label || "Not available")
            );

            const recommendation = escapeHtml(
                String(
                    report.recommendation ||
                    "No recommendation available."
                )
            );

            const riskConfidence = formatConfidence(
                report.risk_confidence
            );

            const lesionConfidence = formatConfidence(
                report.lesion_confidence
            );

            const createdAt = formatDate(
                report.created_at
            );

            const imageUrl = report.image_path
                ? getReportFileUrl(report.image_path, "uploads")
                : null;

            // Notes belonging to this patient
            const patientNotes = doctorRequests
                .filter(request =>
                    String(request.patient_id) ===
                    String(report.user_id)
                )
                .sort((a, b) => {
                    return new Date(
                        b.updated_at || b.created_at || 0
                    ) - new Date(
                        a.updated_at || a.created_at || 0
                    );
                });

            const notesHTML = patientNotes.length
                ? patientNotes.map(request => {

                    const note = request.doctor_note
                        ? escapeHtml(String(request.doctor_note))
                        : "No doctor note was recorded.";

                    const status = escapeHtml(
                        String(request.status || "Unknown")
                    );

                    const noteDate = formatDate(
                        request.updated_at ||
                        request.created_at
                    );

                    return `
                        <div class="info-card"
                             style="margin-bottom:12px;">

                            <p>
                                <strong>Status:</strong>
                                ${status}
                            </p>

                            <p>
                                <strong>Date:</strong>
                                ${escapeHtml(noteDate)}
                            </p>

                            <p>
                                <strong>Doctor's Note:</strong>
                            </p>

                            <p>${note}</p>

                        </div>
                    `;

                }).join("")
                : `
                    <div class="info-card">
                        <p>
                            No consultation notes are available
                            for this patient yet.
                        </p>
                    </div>
                `;

            return `

                <article class="result-card"
                         style="margin-bottom:24px;">

                    <h2>Patient: ${username}</h2>

                    <p>
                        <strong>Report Date:</strong>
                        ${escapeHtml(createdAt)}
                    </p>

                    <div class="ai-analysis-tabs"
                         role="tablist"
                         style="
                            display:flex;
                            flex-wrap:wrap;
                            gap:10px;
                            margin:20px 0;
                         ">

                        <button
                            type="button"
                            class="ai-analysis-tab"
                            data-tab="patient"
                            onclick="switchAIAnalysisTab('${cardId}','patient')">
                            Patient's Report
                        </button>

                        <button
                            type="button"
                            class="ai-analysis-tab"
                            data-tab="results"
                            onclick="switchAIAnalysisTab('${cardId}','results')">
                            AI Results
                        </button>

                        <button
                            type="button"
                            class="ai-analysis-tab"
                            data-tab="doctor"
                            onclick="switchAIAnalysisTab('${cardId}','doctor')">
                            Doctor's Review
                        </button>

                    </div>

                    <!-- PATIENT'S REPORT -->

                    <div id="${cardId}-patient"
                         class="ai-analysis-panel">

                        <h3>Patient's Image</h3>

                        ${
                            imageUrl
                                ? `
                                    <img
                                        src="${escapeHtml(imageUrl)}"
                                        alt="Patient's uploaded screening image"
                                        class="result-image"
                                        style="
                                            width:100%;
                                            max-width:550px;
                                            border-radius:15px;
                                            display:block;
                                            margin:12px 0 24px;
                                        "
                                    >
                                `
                                : `
                                    <div class="info-card">
                                        Patient image is not available.
                                    </div>
                                `
                        }

                        <h3>Report Details</h3>

                        <div class="info-card">
                            <p><strong>Patient:</strong> ${username}</p>
                            <p><strong>Report ID:</strong>
                                ${escapeHtml(String(report.id ?? "Not available"))}
                            </p>
                            <p><strong>Date:</strong>
                                ${escapeHtml(createdAt)}
                            </p>
                        </div>

                        <h3>Report Information</h3>

                        <div class="info-card">
                            <p><strong>Preliminary Risk:</strong>
                                ${riskLabel}
                            </p>

                            <p><strong>Lesion Category:</strong>
                                ${lesionLabel}
                            </p>

                            <p><strong>Risk Confidence:</strong>
                                ${escapeHtml(riskConfidence)}
                            </p>

                            <p><strong>Lesion Confidence:</strong>
                                ${escapeHtml(lesionConfidence)}
                            </p>
                        </div>

                        <h3>Report Summary</h3>

                        <div class="info-card">
                            <p>${recommendation}</p>
                        </div>

                    </div>

                    <!-- AI RESULTS -->

                    <div id="${cardId}-results"
                         class="ai-analysis-panel"
                         style="display:none;">

                        <h3>Preliminary Risk Indication</h3>

                        <div class="info-card">
                            <p><strong>Risk Category:</strong>
                                ${riskLabel}
                            </p>

                            <p><strong>Confidence:</strong>
                                ${escapeHtml(riskConfidence)}
                            </p>
                        </div>

                        <h3>7-Class Lesion Indication</h3>

                        <div class="info-card">
                            <p><strong>Predicted Category:</strong>
                                ${lesionLabel}
                            </p>

                            <p><strong>Confidence:</strong>
                                ${escapeHtml(lesionConfidence)}
                            </p>
                        </div>

                        <h3>AI Explainer</h3>

                        <div class="info-card">
                            <p>
                                The risk result represents the
                                model's preliminary risk indication
                                for the submitted image.
                            </p>

                            <p>
                                The lesion category represents the
                                model's predicted category among its
                                trained seven classes.
                            </p>

                            <p>
                                Confidence indicates the model's
                                reported confidence in its prediction.
                                It does not establish diagnostic
                                certainty.
                            </p>
                        </div>

                        <h3>AI Recommendation</h3>

                        <div class="info-card">
                            <p>${recommendation}</p>
                        </div>

                        <button
                            type="button"
                            class="primary-button"
                            onclick="openGradCAM()">
                            View Grad-CAM Explanation
                        </button>

                        <div class="info-card"
                             style="margin-top:18px;">

                            <strong>Important Notice</strong>

                            <p>
                                This AI system provides preliminary
                                screening support only. It does not
                                provide a confirmed medical diagnosis.
                            </p>

                        </div>

                    </div>

                    <!-- DOCTOR'S REVIEW -->

                    <div id="${cardId}-doctor"
                         class="ai-analysis-panel"
                         style="display:none;">

                        <h3>ABCDE Observations</h3>

                        <div class="info-card">
                            <p>
                                ABCDE observations have not been
                                recorded in the available report.
                            </p>
                        </div>

                        <h3>Doctor's Notes</h3>

                        ${notesHTML}

                        <h3>Recommendations</h3>

                        <div class="info-card">
                            <p>${recommendation}</p>
                        </div>

                        <h3>Follow-up Information</h3>

                        ${
                            patientNotes.length
                                ? notesHTML
                                : `
                                    <div class="info-card">
                                        <p>
                                            No consultation or
                                            follow-up information
                                            is available yet.
                                        </p>
                                    </div>
                                `
                        }

                    </div>

                </article>

            `;

        }).join("");

        // Activate first tab for every report
        reports.forEach((report, index) => {
            switchAIAnalysisTab(`aiReport${index}`, "patient");
        });

        showScreen("aiAnalysisScreen");

        console.log(
            "AI Analysis loaded:",
            reports.length,
            "reports"
        );

    } catch (error) {

        console.error("AI Analysis error:", error);

        alert(
            `Unable to open AI Analysis: ${error.message}`
        );
    }
};


// ============================================================
// AI ANALYSIS TAB SWITCHING
// ============================================================

window.switchAIAnalysisTab = function (cardId, tabName) {

    const allowedTabs = [
        "patient",
        "results",
        "doctor"
    ];

    if (!allowedTabs.includes(tabName)) return;

    const card = document.getElementById(
        `${cardId}-patient`
    )?.closest(".result-card");

    if (!card) return;

    allowedTabs.forEach(tab => {

        const panel = document.getElementById(
            `${cardId}-${tab}`
        );

        if (panel) {
            panel.style.display =
                tab === tabName ? "block" : "none";
        }

    });

    card.querySelectorAll(".ai-analysis-tab")
        .forEach(button => {

            const active =
                button.dataset.tab === tabName;

            button.style.background = active
                ? "var(--primary, #2563eb)"
                : "var(--bg-soft, #f3f4f6)";

            button.style.color = active
                ? "#ffffff"
                : "var(--text, #333333)";

            button.style.border = active
                ? "1px solid var(--primary, #2563eb)"
                : "1px solid var(--border, #dddddd)";

            button.style.borderRadius = "12px";
            button.style.padding = "11px 16px";
            button.style.cursor = "pointer";
            button.style.transition = "all 0.22s ease";

            button.setAttribute(
                "aria-selected",
                active ? "true" : "false"
            );

        });

};

// ============================================================
// GRAD-CAM EXPLAINABILITY PAGE
// ============================================================


window.openGradCAM = async function () {

    const token = localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/reports`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (response.status === 401) {
            clearStoredLoginAndGoHome();
            alert("Your session has expired. Please login again.");
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load saved reports.");
        }

        const data = await response.json();
        const reports = Array.isArray(data.reports)
            ? data.reports
            : [];

        // Open Grad-CAM screen even when there are no reports
        showScreen("gradcamScreen");

        const select = document.getElementById("gradcamReportSelect");
        const resultArea = document.getElementById("gradcamResultArea");

        if (!select || !resultArea) {
            throw new Error("Grad-CAM screen elements not found.");
        }

        // EMPTY STATE
        if (reports.length === 0) {

            select.innerHTML = `
                <option value="">No saved reports available</option>
            `;

            select.disabled = true;

            resultArea.innerHTML = `
                <div class="info-card">
                    <h2>No Saved Reports Yet</h2>
                    <p>
                        Complete an image analysis first.
                        Your saved analysis reports will appear here
                        for Grad-CAM explainability.
                    </p>
                    <p>
                        <strong>Note:</strong>
                        Grad-CAM visualizations are available
                        only when a saved analysis contains
                        the required explanation images.
                    </p>
                </div>
            `;

            return;
        }

        // REPORTS AVAILABLE
        select.disabled = false;

        select.innerHTML = reports.map((report, index) => `
            <option value="${report.id}">
                Report ${index + 1} —
                ${escapeHtml(report.created_at || "Analysis")}
            </option>
        `).join("");

        // Display selected report
        select.onchange = function () {

            const selectedId = Number(this.value);

            const selectedReport = reports.find(
                report => Number(report.id) === selectedId
            );

            if (selectedReport) {
                displayGradCAMReport(selectedReport);
            }
        };

        // Display first report once
        displayGradCAMReport(reports[0]);

    } catch (error) {

        console.error("Grad-CAM page error:", error);

        alert(`Unable to open Grad-CAM: ${error.message}`);
    }
};


// ============================================================
// DISPLAY SELECTED REPORT GRAD-CAM
// ============================================================

window.displayGradCAMReport = function (report) {

    const resultArea =
        document.getElementById("gradcamResultArea");

    if (!resultArea) {
        return;
    }

    const imageUrl =
        getReportFileUrl(
            report.image_path,
            "uploads"
        );

   const overlayUrl = getReportFileUrl(
    report.gradcam_path ||
    report.gradcam_overlay_path ||
    report.overlay_path,
    "results"
);

const heatmapUrl = overlayUrl
    ? overlayUrl.replace(
        "_gradcam_overlay.jpg",
        "_gradcam_heatmap.jpg"
      )
    : null;


    resultArea.innerHTML = `

        <div class="info-card">

            <h2>
                Selected Analysis
            </h2>

            <p>
                <strong>Patient:</strong>
                ${escapeHtml(
                    report.username ||
                    report.patient_username ||
                    "Patient"
                )}
            </p>

            <p>
                <strong>Date:</strong>
                ${escapeHtml(
                    report.created_at ||
                    "Not available"
                )}
            </p>

        </div>


        <div class="info-card">

            <h2>
                Original Image
            </h2>

            ${
                imageUrl
                ? `
                    <img
                        src="${imageUrl}"
                        alt="Original skin lesion"
                        class="report-image"
                    >
                `
                : `
                    <p>
                        Original image is not available.
                    </p>
                `
            }

        </div>


        <div class="gradcam-images">

            <div class="info-card">

                <h2>
                    Grad-CAM Heatmap
                </h2>

                ${
                    heatmapUrl
                    ? `
                        <img
                            src="${heatmapUrl}"
                            alt="Grad-CAM heatmap"
                            class="report-image"
                        >
                    `
                    : `
                        <p>
                            Grad-CAM heatmap is not available
                            for this report.
                        </p>
                    `
                }

            </div>


            <div class="info-card">

                <h2>
                    Grad-CAM Overlay
                </h2>

                ${
                    overlayUrl
                    ? `
                        <img
                            src="${overlayUrl}"
                            alt="Grad-CAM overlay"
                            class="report-image"
                        >
                    `
                    : `
                        <p>
                            Grad-CAM overlay is not available
                            for this report.
                        </p>
                    `
                }

            </div>

        </div>


        <div class="info-card">

            <h2>
                What does this visualization mean?
            </h2>

            <p>
                Grad-CAM highlights image regions that
                contributed more strongly to the CNN's
                predicted lesion category.
            </p>

            <p>
                The highlighted regions represent model
                attention and should not be interpreted
                as proof of cancer or as a medical diagnosis.
            </p>

        </div>

    `;
};
// ============================================================
// DOCTOR — CONSULTATION
// ============================================================

window.openConsultation = async function () {

    const token =
        localStorage.getItem("dermaai_token");

    if (!token) {
        alert("Please login again.");
        return;
    }

    const consultationScreen =
        document.getElementById(
            "consultationScreen"
        );

    const consultationStatus =
        document.getElementById(
            "consultationStatus"
        );

    const consultationList =
        document.getElementById(
            "consultationList"
        );

    if (
        !consultationScreen ||
        !consultationStatus ||
        !consultationList
    ) {
        alert(
            "Consultation screen is missing."
        );
        return;
    }

    showScreen(
        "consultationScreen"
    );

    consultationStatus.textContent =
        "Loading consultation requests...";

    consultationList.innerHTML = "";

    try {

        const response =
            await fetch(
                `${API_BASE_URL}/doctor-requests`,
                {
                    method: "GET",

                    headers: {
                        "Authorization":
                            `Bearer ${token}`
                    }
                }
            );

        const data =
            await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                "Unable to load consultation requests."
            );
        }

        const requests =
            Array.isArray(data.requests)
                ? data.requests
                : [];

        if (requests.length === 0) {

            consultationStatus.textContent =
                "No patient consultation requests found.";

            consultationList.innerHTML = `
                <div class="info-card">
                    <p>
                        There are currently no patient
                        consultation requests.
                    </p>
                </div>
            `;

            return;
        }

        consultationStatus.textContent =
            `${requests.length} consultation request(s) found.`;

        consultationList.innerHTML =
            requests.map(request => {

                const patient =
                    request.patient_username ||
                    request.username ||
                    "User";

                const status =
                    request.status ||
                    "pending";

                const message =
                    request.patient_message ||
                    "No message provided.";

                const note =
                    request.doctor_note ||
                    "";

                return `
                    <div class="info-card">

                        <h2>
                            Patient:
                            ${escapeHtml(patient)}
                        </h2>

                        <p>
                            <strong>Status:</strong>
                            ${escapeHtml(status)}
                        </p>

                        <p>
                            <strong>Patient Message:</strong>
                            ${escapeHtml(message)}
                        </p>

                        <p>
                            <strong>Doctor Note:</strong>
                            ${
                                escapeHtml(
                                    note ||
                                    "No doctor note yet."
                                )
                            }
                        </p>

                        ${
                            status === "accepted"
                            ? `
                                <button
                                    type="button"
                                    onclick="startConsultation(
                                        ${request.id},
                                      ${request.patient_id}
                                    )">

                                    Start Consultation

                                </button>
                            `
                            : ""
                        }

                    </div>
                `;

            }).join("");

    }

    catch (error) {

        console.error(
            "Consultation error:",
            error
        );

        consultationStatus.textContent =
            `Unable to load consultations: ${error.message}`;
    }
};
// ============================================================
// START CONSULTATION
// ============================================================

window.startConsultation = function (requestId, patientId) {

    console.log(
        "Starting consultation:",
        requestId,
        patientId
    );

    showScreen("activeConsultationScreen");

    const patientElement =
        document.getElementById(
            "activeConsultationPatient"
        );

    if (patientElement) {

       patientElement.textContent =
    `Consultation with Patient ID: ${patientId || "NOT RECEIVED"}`;

alert(
    `Request ID: ${requestId}\nPatient ID: ${patientId}`
);

    }

    const messagesElement =
        document.getElementById(
            "consultationMessages"
        );

    if (messagesElement) {

        messagesElement.innerHTML = `
            <p>
                Consultation started.
            </p>
        `;

    }
};
// ============================================================
// LOGOUT
// ============================================================

window.logoutUser = async function () {

    console.log("Logging out...");

    const token =
        localStorage.getItem("dermaai_token");

    if (token) {
        try {
            await fetch(
                `${API_BASE_URL}/logout`,
                {
                    method: "POST",
                    headers: {
                        "Authorization":
                            `Bearer ${token}`
                    }
                }
            );
        }
        catch (error) {
            console.warn(
                "Backend logout failed:",
                error
            );
        }
    }

    localStorage.removeItem(
        "dermaai_token"
    );

    localStorage.removeItem(
        "dermaai_username"
    );

    localStorage.removeItem(
        "dermaai_role"
    );

    selectedRole = null;

    stopCamera();

    showScreen("welcomeScreen");
};

// ============================================================
// DERMAAI WEB PUSH NOTIFICATIONS
// ============================================================

function urlBase64ToUint8Array(base64String) {

    const padding = "=".repeat(
        (4 - (base64String.length % 4)) % 4
    );

    const base64 = (
        base64String +
        padding
    )
        .replace(/-/g, "+")
        .replace(/_/g, "/");

    const rawData = window.atob(base64);

    return Uint8Array.from(
        [...rawData].map(
            char => char.charCodeAt(0)
        )
    );
}


async function registerDermaAIServiceWorker() {

    if (!("serviceWorker" in navigator)) {

        console.warn(
            "Service workers are not supported by this browser."
        );

        return null;
    }

    try {

        const registration =
            await navigator.serviceWorker.register(
                "/service-worker.js"
            );

        console.log(
            "DermaAI service worker registered."
        );

        return registration;

    } catch (error) {

        console.error(
            "Service worker registration failed:",
            error
        );

        return null;
    }
}


async function enableDermaAINotifications() {

    try {

        if (!("Notification" in window)) {

            alert(
                "This browser does not support web notifications."
            );

            return;
        }

        if (!("serviceWorker" in navigator)) {

            alert(
                "This browser does not support service workers."
            );

            return;
        }

        const token =
            localStorage.getItem("dermaai_token");

        if (!token) {

            alert(
                "Please log in before enabling notifications."
            );

            return;
        }

        const registration =
            await registerDermaAIServiceWorker();

        if (!registration) {

            return;
        }

        let permission =
            Notification.permission;

        if (permission !== "granted") {

            permission =
                await Notification.requestPermission();
        }

        if (permission !== "granted") {

            alert(
                "Notification permission was not granted."
            );

            return;
        }

        const publicKeyResponse =
            await fetch(
                `${API_BASE_URL}/push/public-key`
            );

        if (!publicKeyResponse.ok) {

            throw new Error(
                "Could not get the VAPID public key."
            );
        }

        const publicKeyData =
            await publicKeyResponse.json();

        const publicKey =
            publicKeyData.public_key;

        if (!publicKey) {

            throw new Error(
                "VAPID public key is missing."
            );
        }

        let subscription =
            await registration.pushManager.getSubscription();

        if (!subscription) {

            subscription =
                await registration.pushManager.subscribe({

                    userVisibleOnly: true,

                    applicationServerKey:
                        urlBase64ToUint8Array(
                            publicKey
                        )
                });
        }

        const subscriptionResponse =
            await fetch(
                `${API_BASE_URL}/push/subscribe`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "Authorization":
                            `Bearer ${token}`
                    },

                    body: JSON.stringify(
                        subscription.toJSON()
                    )
                }
            );

        if (!subscriptionResponse.ok) {

            const errorText =
                await subscriptionResponse.text();

            throw new Error(
                `Subscription failed: ${errorText}`
            );
        }

        console.log(
            "DermaAI push notifications enabled."
        );
	
	markNotificationsEnabled();

const currentUserId =
    localStorage.getItem("dermaai_user_id");

if (currentUserId) {

    localStorage.setItem(
        `dermaai_notifications_enabled_${currentUserId}`,
        "true"
    );
}

alert(
    "🔔 DermaAI notifications are now enabled."
);


    } catch (error) {

        console.error(
            "Notification setup failed:",
            error
        );

        alert(
            "Unable to enable notifications.\n\n" +
            error.message
        );
    }
}


// Automatically register the service worker.
// Permission is requested only when the user clicks
// the Enable Notifications button.

window.addEventListener(
    "load",
    function () {

        registerDermaAIServiceWorker();

    }
);

// ============================================================
// NOTIFICATION BUTTON STATE
// ============================================================

function markNotificationsEnabled() {

    const currentRole =
        localStorage.getItem("dermaai_role");

    let button = null;

    if (currentRole === "user") {

        const userScreen =
            document.getElementById("userScreen");

        if (userScreen) {
            button =
                userScreen.querySelector(
                    ".notification-button"
                );
        }

    } else if (currentRole === "doctor") {

        const doctorScreen =
            document.getElementById("doctorScreen");

        if (doctorScreen) {
            button =
                doctorScreen.querySelector(
                    ".notification-button"
                );
        }
    }

    if (button) {

        button.textContent =
            "✓ Notifications Enabled";

        button.disabled = true;
    }
}

function restoreNotificationButtonState() {

    const currentRole =
        localStorage.getItem("dermaai_role");

    const currentUserId =
        localStorage.getItem("dermaai_user_id");

    if (!currentRole || !currentUserId) {
        return;
    }

    const enabled =
        localStorage.getItem(
            `dermaai_notifications_enabled_${currentUserId}`
        );

    if (enabled !== "true") {
        return;
    }

    let button = null;

    if (currentRole === "user") {

        const userScreen =
            document.getElementById("userScreen");

        if (userScreen) {
            button =
                userScreen.querySelector(
                    ".notification-button"
                );
        }

    } else if (currentRole === "doctor") {

        const doctorScreen =
            document.getElementById("doctorScreen");

        if (doctorScreen) {
            button =
                doctorScreen.querySelector(
                    ".notification-button"
                );
        }
    }

    if (button) {

        button.textContent =
            "✓ Notifications Enabled";

        button.disabled = true;
    }
}

// ============================================================
// RESET NOTIFICATION BUTTON STATE
// ============================================================

function resetNotificationButtonState() {

    document
        .querySelectorAll(".notification-button")
        .forEach(button => {

            button.textContent =
                "Enable Notifications";

            button.disabled = false;

        });
}

restoreNotificationButtonState();


/* =====================================================
   DERMAAI USER AI ASSISTANT
===================================================== */

window.askDermaAssistant = function (question) {
    const input = document.getElementById("dermaAssistantInput");
    if (!input) return;

    input.value = question;
    window.sendDermaAssistantMessage();
};



window.sendDermaAssistantMessage = async function () {
    const input = document.getElementById("dermaAssistantInput");

    if (!input) return;

    const question = input.value.trim();
    if (!question) return;

    const token = localStorage.getItem("dermaai_token");

    if (!token) {
        addAssistantMessage("Please log in to use DermaAI Assistant.", "assistant");
        return;
    }

    const hasGreeting = /\b(hi|hello)\b/i.test(question);

    addAssistantMessage(question, "user");
    input.value = "";
    input.disabled = true;

    try {

        // Reply directly to a greeting-only message
        if (hasGreeting && /^(hi|hello)[!.?,\s]*$/i.test(question)) {
            addAssistantMessage(
                "Hello! I'm your DermaAI Assistant. How can I help you today?",
                "assistant"
            );
            return;
        }

        const response = await fetch(`${API_BASE_URL}/assistant/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                message: question,
                history: []
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Assistant request failed.");
        }

        const reply = hasGreeting
            ? "Hello! I'm your DermaAI Assistant. " + data.reply
            : data.reply;

        addAssistantMessage(reply, "assistant");

    } catch (error) {
        console.error("DermaAI Assistant Error:", error);

        addAssistantMessage(
            "I'm having trouble connecting right now. Please try again.",
            "assistant"
        );

    } finally {
        input.disabled = false;
        input.focus();
    }
};



function addAssistantMessage(message, sender) {
    const messages = document.getElementById("dermaAssistantMessages");
    if (!messages) return;

    const bubble = document.createElement("div");
    bubble.className = "assistant-message";

    if (sender === "user") {
        bubble.style.alignSelf = "flex-end";
        bubble.style.background = "var(--primary)";
        bubble.style.color = "#fff";
    }

    bubble.textContent = message;
    messages.appendChild(bubble);
    messages.scrollTop = messages.scrollHeight;
}


