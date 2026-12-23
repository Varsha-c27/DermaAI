// ============================================================
// DERMAAI PUSH NOTIFICATION SERVICE WORKER
// ============================================================

self.addEventListener(
    "push",
    function (event) {

        let data = {
            title: "DermaAI",
            body: "You have a new notification.",
            url: "/"
        };

        try {
            if (event.data) {
                data = event.data.json();
            }
        }
        catch (error) {
            console.error(
                "Unable to parse push payload:",
                error
            );
        }

        const notificationOptions = {
            body: data.body || "",
            data: {
                url: data.url || "/"
            }
        };

        event.waitUntil(
            self.registration.showNotification(
                data.title || "DermaAI",
                notificationOptions
            )
        );
    }
);


self.addEventListener(
    "notificationclick",
    function (event) {

        event.notification.close();

        const targetUrl =
            event.notification.data?.url || "/";

        event.waitUntil(
            clients.matchAll({
                type: "window",
                includeUncontrolled: true
            }).then(function (clientList) {

                for (const client of clientList) {
                    if ("focus" in client) {
                        return client
                            .navigate(targetUrl)
                            .then(() => client.focus());
                    }
                }

                if (clients.openWindow) {
                    return clients.openWindow(
                        targetUrl
                    );
                }

                return undefined;
            })
        );
    }
);
