import tkinter as tk
from PIL import ImageGrab, ImageTk
import os

class SnipTool:
    def __init__(self):
        self.x1 = self.y1 = self.x2 = self.y2 = 0
        self.snip_window = None
        self.canvas = None
        self.snipped_image_path = "snipped_image.png"  # Default save location for snip

    def on_click(self, e):
        """Store the starting point of the snip (mouse press)."""
        self.x1, self.y1 = e.x, e.y

    def on_drag(self, e):
        """Update the rectangle being drawn while dragging."""
        self.x2, self.y2 = e.x, e.y
        self.canvas.delete("rect")
        self.canvas.create_rectangle(
            self.x1, self.y1, self.x2, self.y2,
            outline="red", tag="rect"
        )

    def on_release(self, e):
        """Capture the selected region of the screen when the mouse is released."""
        self.snip_window.withdraw()
        self.capture_snip(self.x1, self.y1, self.x2, self.y2)

    def on_close(self):
        """Prevent closing the snip window directly (just hide it)."""
        self.snip_window.withdraw()

    def capture_snip(self, x1, y1, x2, y2):
        """Capture the snip region from the screen and save it."""
        try:
            print(f"[DEBUG] Capturing region: ({x1}, {y1}, {x2}, {y2})")
            snipped_image = ImageGrab.grab(bbox=(x1, y1, x2, y2))  # Capture the screen region
            snipped_image.save(self.snipped_image_path)  # Save the snip as a PNG file
            print(f"[DEBUG] Snip saved to {self.snipped_image_path}")
            self.show_preview(snipped_image)
        except Exception as e:
            print(f"[ERROR] Failed to capture snip: {str(e)}")

    def show_preview(self, image):
        """Show a preview of the captured snip in a new window."""
        preview_window = tk.Toplevel(self.snip_window)
        preview_window.title("Snip Preview")

        # Convert the snip image to a format that Tkinter can display
        image_preview = ImageTk.PhotoImage(image)

        label = tk.Label(preview_window, image=image_preview)
        label.image = image_preview  # Keep a reference to avoid garbage collection
        label.pack()

        # Option to save or process the snip further
        save_button = tk.Button(preview_window, text="Save Snip", command=self.save_snip)
        save_button.pack()

    def save_snip(self):
        """Save the snip to the default or user-defined location."""
        print(f"[DEBUG] Snip saved at {self.snipped_image_path}")
        # You can use a file dialog here to save the snip to another location if needed.

    def select_region(self):
        """
        Opens a fullscreen transparent window for region selection.
        
        Returns:
        - (x1, y1, x2, y2): Coordinates of the selected region.
        """
        self.snip_window = tk.Toplevel()
        self.snip_window.attributes("-fullscreen", True)
        self.snip_window.attributes("-alpha", 0.3)  # Set transparency

        self.canvas = tk.Canvas(self.snip_window, bg="gray")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Bind mouse events for region selection
        self.canvas.bind("<ButtonPress-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        # Prevent window close from killing the tool
        self.snip_window.protocol("WM_DELETE_WINDOW", self.on_close)

        self.snip_window.mainloop()
        return self.x1, self.y1, self.x2, self.y2


# You can use the following line to initialize and start the snipping process
if __name__ == "__main__":
    snip_tool = SnipTool()
    snip_tool.select_region()  # Start the snipping tool
