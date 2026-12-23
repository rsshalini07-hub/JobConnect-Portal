document.addEventListener("DOMContentLoaded", function () {

    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const chatMessages = document.getElementById("chatMessages");
    const sendButton = document.getElementById("sendButton");

    if (!chatForm || !chatInput || !chatMessages || !sendButton) {
        return;
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function addMessage(message, type) {

        const messageRow = document.createElement("div");
        messageRow.className = "message " +
            (type === "user" ? "user-message" : "bot-message");

        if (type === "bot") {
            const avatar = document.createElement("div");
            avatar.className = "message-avatar";

            const icon = document.createElement("i");
            icon.className = "fa-solid fa-robot";

            avatar.appendChild(icon);
            messageRow.appendChild(avatar);
        }

        const content = document.createElement("div");
        content.className = "message-content";

        // textContent prevents HTML/script injection.
        content.textContent = message;

        messageRow.appendChild(content);
        chatMessages.appendChild(messageRow);

        scrollToBottom();

        return messageRow;
    }

    function showTyping() {

        const typing = document.createElement("div");
        typing.className = "message bot-message";
        typing.id = "typingIndicator";

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";

        const icon = document.createElement("i");
        icon.className = "fa-solid fa-robot";

        avatar.appendChild(icon);

        const indicator = document.createElement("div");
        indicator.className = "message-content typing-indicator";

        for (let i = 0; i < 3; i++) {
            const dot = document.createElement("span");
            indicator.appendChild(dot);
        }

        typing.appendChild(avatar);
        typing.appendChild(indicator);

        chatMessages.appendChild(typing);

        scrollToBottom();
    }

    function removeTyping() {
        const typing = document.getElementById("typingIndicator");

        if (typing) {
            typing.remove();
        }
    }

    chatForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const message = chatInput.value.trim();

        if (!message) {
            return;
        }

        if (message.length > 500) {
            addMessage(
                "Please keep your message under 500 characters.",
                "bot"
            );
            return;
        }

        addMessage(message, "user");

        chatInput.value = "";
        sendButton.disabled = true;

        showTyping();

        try {

            const formData = new FormData(chatForm);

            formData.set("message", message);

            const response = await fetch(chatForm.action, {
                method: "POST",
                body: formData,
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                },
                credentials: "same-origin"
            });

            const data = await response.json();

            removeTyping();

            if (!response.ok || !data.success) {
                addMessage(
                    data.reply || "Unable to process your message. Please try again.",
                    "bot"
                );
                return;
            }

            addMessage(data.reply, "bot");

        } catch (error) {

            removeTyping();

            addMessage(
                "Connection error. Please check your internet connection and try again.",
                "bot"
            );

        } finally {

            sendButton.disabled = false;
            chatInput.focus();

        }

    });

    document.querySelectorAll(".suggestion-btn").forEach(function (button) {

        button.addEventListener("click", function () {

            chatInput.value = button.textContent.trim();
            chatForm.requestSubmit();

        });

    });

});