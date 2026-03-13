import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib.patches import Polygon, Rectangle, Arc, Circle, FancyBboxPatch
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Import optional dependencies
try:
    import ezdxf
    EZDXF_AVAILABLE = True
except ImportError:
    EZDXF_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

class AutoCADBoltGenerator:
    # Bolt standards for different sizes (ISO 4014/4017)
    BOLT_STANDARDS = {
        'M6': {
            'nominal_diameter': 6.0,
            'pitch': 1.0,
            'head_width': 10.0,
            'head_height': 4.0,
            'head_diameter_circle': 11.5,
            'underhead_fillet_radius': 0.25,
            'thread_runout': 2.0,
            'shank_length': 30.0,
            'thread_length': 18.0,
            'total_length': 48.0,
            'washer_thickness': 1.6,
            'washer_diameter': 12.0,
        },
        'M8': {
            'nominal_diameter': 8.0,
            'pitch': 1.25,
            'head_width': 13.0,
            'head_height': 5.3,
            'head_diameter_circle': 15.0,
            'underhead_fillet_radius': 0.4,
            'thread_runout': 2.5,
            'shank_length': 35.0,
            'thread_length': 22.0,
            'total_length': 57.0,
            'washer_thickness': 1.6,
            'washer_diameter': 16.0,
        },
        'M10': {
            'nominal_diameter': 10.0,
            'pitch': 1.5,
            'head_width': 17.0,
            'head_height': 6.6,
            'head_diameter_circle': 19.6,
            'underhead_fillet_radius': 0.4,
            'thread_runout': 3.0,
            'shank_length': 40.0,
            'thread_length': 25.0,
            'total_length': 65.0,
            'washer_thickness': 2.0,
            'washer_diameter': 20.0,
        },
        'M12': {
            'nominal_diameter': 12.0,
            'pitch': 1.75,
            'head_width': 19.0,
            'head_height': 7.5,
            'head_diameter_circle': 22.0,
            'underhead_fillet_radius': 0.6,
            'thread_runout': 3.5,
            'shank_length': 45.0,
            'thread_length': 30.0,
            'total_length': 75.0,
            'washer_thickness': 2.5,
            'washer_diameter': 24.0,
        },
        'M16': {
            'nominal_diameter': 16.0,
            'pitch': 2.0,
            'head_width': 24.0,
            'head_height': 10.0,
            'head_diameter_circle': 27.7,
            'underhead_fillet_radius': 0.6,
            'thread_runout': 4.0,
            'shank_length': 55.0,
            'thread_length': 35.0,
            'total_length': 90.0,
            'washer_thickness': 3.0,
            'washer_diameter': 30.0,
        },
        'M20': {
            'nominal_diameter': 20.0,
            'pitch': 2.5,
            'head_width': 30.0,
            'head_height': 12.5,
            'head_diameter_circle': 34.6,
            'underhead_fillet_radius': 0.8,
            'thread_runout': 5.0,
            'shank_length': 65.0,
            'thread_length': 40.0,
            'total_length': 105.0,
            'washer_thickness': 3.0,
            'washer_diameter': 37.0,
        }
    }
    
    def __init__(self, root):
        self.root = root
        self.root.title("AutoCAD-Style Bolt Generator")
        self.root.geometry("1400x900")
        
        # Initialize variables
        self.current_bolt = 'M10'
        self.params = self.BOLT_STANDARDS['M10'].copy()
        self.dragging = False
        self.drag_point = None
        self.drag_offset = (0, 0)
        self.edit_mode = True  # True = Edit points, False = Move bolt
        self.dark_theme = True
        self.regenerate_timer = None
        
        # AutoCAD-style colors (similar to AutoCAD dark theme)
        self.colors = {
            'background': '#1E1E1E',
            'foreground': '#FFFFFF',
            'accent': '#4A90E2',
            'grid': '#2D2D30',
            'geometry': '#D4D4D4',
            'dimension': '#FFFF00',
            'control_points': '#FF6B6B',
            'thread': '#FFA500',
            'head': '#4A90E2',
            'shank': '#50E3C2',
            'washer': '#FFD166',
        }
        
        # Build GUI
        self.setup_styles()
        self.build_gui()
        
        # Initial generation
        self.root.after(100, self.generate_bolt)

    def setup_styles(self):
        """Setup tkinter styles"""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Configure colors based on theme
        if self.dark_theme:
            bg = self.colors['background']
            fg = self.colors['foreground']
        else:
            bg = '#FFFFFF'
            fg = '#000000'
        
        self.style.configure('TLabel', background=bg, foreground=fg)
        self.style.configure('TLabelframe', background=bg, foreground=fg)
        self.style.configure('TLabelframe.Label', background=bg, foreground=fg)
        self.style.configure('TButton', padding=5)
        
        # Special button styles
        self.style.configure('Accent.TButton', 
                           background=self.colors['accent'],
                           foreground='white',
                           font=('Arial', 9, 'bold'))
        
        self.style.configure('Action.TButton',
                           background='#2D2D30',
                           foreground='white',
                           font=('Arial', 9))

    def build_gui(self):
        """Build the main GUI"""
        # Main container
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Controls
        left_panel = ttk.Frame(main_container, width=400)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Bolt selection
        self.build_bolt_selection(left_panel)
        
        # Parameter controls
        self.build_parameter_controls(left_panel)
        
        # View controls
        self.build_view_controls(left_panel)
        
        # Action buttons
        self.build_action_buttons(left_panel)
        
        # Export section
        self.build_export_section(left_panel)
        
        # Right panel - Drawing area
        right_panel = ttk.LabelFrame(main_container, text="2D Drawing View", padding=5)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.build_drawing_area(right_panel)
        
        # Status bar
        self.build_status_bar()

    def build_bolt_selection(self, parent):
        """Build bolt type selection section"""
        frame = ttk.LabelFrame(parent, text="Bolt Type", padding=10)
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Bolt type dropdown
        bolt_types = list(self.BOLT_STANDARDS.keys())
        self.bolt_var = tk.StringVar(value=self.current_bolt)
        
        bolt_combo = ttk.Combobox(
            frame,
            textvariable=self.bolt_var,
            values=bolt_types,
            state='readonly',
            font=('Arial', 10),
            width=15
        )
        bolt_combo.pack(pady=5)
        bolt_combo.bind('<<ComboboxSelected>>', self.on_bolt_change)
        
        # Bolt info
        info_frame = ttk.Frame(frame)
        info_frame.pack(fill=tk.X, pady=5)
        
        self.bolt_info = ttk.Label(
            info_frame,
            text=f"Diameter: {self.params['nominal_diameter']}mm | Pitch: {self.params['pitch']}mm",
            font=('Arial', 9)
        )
        self.bolt_info.pack()

    def on_bolt_change(self, event=None):
        """Handle bolt type change"""
        new_bolt = self.bolt_var.get()
        if new_bolt in self.BOLT_STANDARDS:
            self.current_bolt = new_bolt
            self.params = self.BOLT_STANDARDS[new_bolt].copy()
            
            # Update parameter widgets
            for key in self.param_vars:
                if key in self.params:
                    self.param_vars[key].set(self.params[key])
            
            # Update info
            self.bolt_info.config(
                text=f"Diameter: {self.params['nominal_diameter']}mm | Pitch: {self.params['pitch']}mm"
            )
            
            self.generate_bolt()
            self.status_var.set(f"Changed to {new_bolt} bolt")

    def build_parameter_controls(self, parent):
        """Build parameter control widgets"""
        # Create scrollable frame for parameters
        param_frame = ttk.LabelFrame(parent, text="Parameters", padding=5)
        param_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Create canvas for scrolling
        canvas = tk.Canvas(param_frame, highlightthickness=0, height=350)
        scrollbar = ttk.Scrollbar(param_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=2)
        scrollbar.pack(side="right", fill="y", padx=(0, 2))
        
        # Parameter definitions
        param_sections = [
            ('Bolt Head', [
                ('head_width', 'Head Width (mm):', 8, 35, 0.1),
                ('head_height', 'Head Height (mm):', 3, 15, 0.1),
            ]),
            ('Bolt Shank', [
                ('nominal_diameter', 'Diameter (mm):', 5, 25, 0.1),
                ('shank_length', 'Shank Length (mm):', 10, 150, 1),
                ('total_length', 'Total Length (mm):', 20, 200, 1),
            ]),
            ('Thread Details', [
                ('pitch', 'Thread Pitch (mm):', 0.5, 4.0, 0.1),
                ('thread_length', 'Thread Length (mm):', 10, 100, 1),
                ('thread_runout', 'Thread Runout (mm):', 1, 10, 0.1),
            ]),
            ('Other Features', [
                ('underhead_fillet_radius', 'Fillet Radius (mm):', 0.1, 2.0, 0.1),
                ('washer_diameter', 'Washer Diameter (mm):', 10, 50, 0.5),
                ('washer_thickness', 'Washer Thickness (mm):', 1, 6, 0.5),
            ]),
        ]
        
        self.param_vars = {}
        for section_title, params in param_sections:
            section_frame = ttk.LabelFrame(scrollable_frame, text=section_title, padding=8)
            section_frame.pack(fill=tk.X, pady=5, padx=2)
            
            for param_name, label, min_val, max_val, inc in params:
                row_frame = ttk.Frame(section_frame)
                row_frame.pack(fill=tk.X, pady=2)
                
                # Label
                ttk.Label(row_frame, text=label, width=22, anchor='w').pack(side=tk.LEFT)
                
                # Variable
                var = tk.DoubleVar(value=self.params.get(param_name, (min_val + max_val) / 2))
                self.param_vars[param_name] = var
                
                # Spinbox
                spinbox = ttk.Spinbox(
                    row_frame,
                    from_=min_val,
                    to=max_val,
                    textvariable=var,
                    width=10,
                    increment=inc
                )
                spinbox.pack(side=tk.LEFT, padx=5)
                
                # Value label
                value_label = ttk.Label(row_frame, text=f"{var.get():.1f}", width=6)
                value_label.pack(side=tk.LEFT)
                
                # Update function
                def update_param(param=param_name, lbl=value_label):
                    try:
                        val = self.param_vars[param].get()
                        self.params[param] = val
                        lbl.config(text=f"{val:.1f}")
                        self.schedule_regenerate()
                    except:
                        pass
                
                # Bind changes
                var.trace_add('write', lambda *args, p=param_name, l=value_label: update_param(p, l))
                spinbox.bind('<Return>', lambda e, p=param_name, l=value_label: update_param(p, l))

    def build_view_controls(self, parent):
        """Build view control widgets"""
        frame = ttk.LabelFrame(parent, text="View Controls", padding=10)
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Theme toggle
        theme_frame = ttk.Frame(frame)
        theme_frame.pack(fill=tk.X, pady=2)
        
        self.theme_btn = ttk.Button(
            theme_frame,
            text="🌙 Dark Theme",
            command=self.toggle_theme,
            style='Action.TButton',
            width=15
        )
        self.theme_btn.pack(side=tk.LEFT, padx=2)
        
        # Edit/Mode toggle
        self.mode_btn = ttk.Button(
            theme_frame,
            text="✏️ Edit Points",
            command=self.toggle_mode,
            style='Action.TButton',
            width=15
        )
        self.mode_btn.pack(side=tk.LEFT, padx=2)
        
        # Display options
        options_frame = ttk.Frame(frame)
        options_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.display_vars = {
            'show_grid': tk.BooleanVar(value=True),
            'show_dimensions': tk.BooleanVar(value=True),
            'show_control_points': tk.BooleanVar(value=True),
            'show_center_lines': tk.BooleanVar(value=True),
            'color_coded': tk.BooleanVar(value=True),
        }
        
        options = [
            ('Grid', 'show_grid'),
            ('Dimensions', 'show_dimensions'),
            ('Control Points', 'show_control_points'),
            ('Center Lines', 'show_center_lines'),
            ('Color Coded', 'color_coded'),
        ]
        
        for i, (text, var_name) in enumerate(options):
            cb = ttk.Checkbutton(
                options_frame,
                text=text,
                variable=self.display_vars[var_name],
                command=self.generate_bolt
            )
            cb.grid(row=i//3, column=i%3, padx=2, pady=2, sticky='w')

    def build_action_buttons(self, parent):
        """Build action buttons"""
        frame = ttk.LabelFrame(parent, text="Actions", padding=10)
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Button grid
        buttons = [
            ("🔄 Regenerate", self.generate_bolt, 'Accent.TButton'),
            ("⚙️ Reset", self.reset_params, 'Action.TButton'),
            ("🗑️ Clear", self.clear_canvas, 'Action.TButton'),
            ("📐 Auto-Fit", self.auto_fit, 'Action.TButton'),
            ("🎨 Colors", self.show_color_picker, 'Action.TButton'),
            ("➕ Add Nut", self.add_nut, 'Action.TButton'),
        ]
        
        for i, (text, command, style) in enumerate(buttons):
            btn = ttk.Button(
                frame,
                text=text,
                command=command,
                style=style,
                width=18
            )
            btn.grid(row=i//2, column=i%2, padx=2, pady=2, sticky='ew')
        
        # Configure grid
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

    def build_export_section(self, parent):
        """Build export section"""
        frame = ttk.LabelFrame(parent, text="Export", padding=10)
        frame.pack(fill=tk.X)
        
        # Format selection
        format_frame = ttk.Frame(frame)
        format_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(format_frame, text="Format:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.export_format = tk.StringVar(value="DXF")
        formats = ["DXF", "PDF", "DWG", "PNG", "SVG"]
        
        format_combo = ttk.Combobox(
            format_frame,
            textvariable=self.export_format,
            values=formats,
            state='readonly',
            width=12
        )
        format_combo.pack(side=tk.LEFT)
        
        # Export button
        export_btn = ttk.Button(
            frame,
            text="📤 Export Drawing",
            command=self.export_current,
            style='Accent.TButton'
        )
        export_btn.pack(pady=5)
        
        # Quick export buttons
        quick_frame = ttk.Frame(frame)
        quick_frame.pack(fill=tk.X, pady=5)
        
        quick_exports = [
            ("📐 DXF", self.export_dxf),
            ("📄 PDF", self.export_pdf),
            ("📏 DWG", self.export_dwg),
            ("🖼️ PNG", self.export_image),
        ]
        
        for i, (text, command) in enumerate(quick_exports):
            btn = ttk.Button(
                quick_frame,
                text=text,
                command=command,
                style='Action.TButton',
                width=12
            )
            btn.grid(row=i//2, column=i%2, padx=2, pady=2, sticky='ew')
        
        quick_frame.columnconfigure(0, weight=1)
        quick_frame.columnconfigure(1, weight=1)

    def build_drawing_area(self, parent):
        """Build the drawing area with matplotlib"""
        # Create figure with AutoCAD-style background
        self.fig = Figure(figsize=(8, 8), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(self.colors['background'])
        
        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Add toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, parent)
        self.toolbar.update()
        
        # Connect events for interactive editing
        self.canvas.mpl_connect('button_press_event', self.on_mouse_press)
        self.canvas.mpl_connect('button_release_event', self.on_mouse_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_mouse_move)
        self.canvas.mpl_connect('scroll_event', self.on_mouse_scroll)

    def build_status_bar(self):
        """Build status bar"""
        self.status_var = tk.StringVar(value=f"Ready - {self.current_bolt} Bolt")
        status_bar = ttk.Label(
            self.root,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            padding=5,
            font=('Arial', 9)
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM, pady=(5, 0))

    def toggle_theme(self):
        """Toggle between dark and light themes"""
        self.dark_theme = not self.dark_theme
        if self.dark_theme:
            self.colors['background'] = '#1E1E1E'
            self.colors['foreground'] = '#FFFFFF'
            self.colors['grid'] = '#2D2D30'
            self.theme_btn.config(text="☀️ Light Theme")
        else:
            self.colors['background'] = '#FFFFFF'
            self.colors['foreground'] = '#000000'
            self.colors['grid'] = '#E0E0E0'
            self.theme_btn.config(text="🌙 Dark Theme")
        
        self.generate_bolt()

    def toggle_mode(self):
        """Toggle between edit and move modes"""
        self.edit_mode = not self.edit_mode
        if self.edit_mode:
            self.mode_btn.config(text="✏️ Edit Points")
            self.status_var.set("Edit mode: Drag control points")
        else:
            self.mode_btn.config(text="🔄 Move Bolt")
            self.status_var.set("Move mode: Drag to move bolt")
        
        self.generate_bolt()

    def show_color_picker(self):
        """Show color picker dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Color Settings")
        dialog.geometry("300x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - 150
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - 200
        dialog.geometry(f"+{x}+{y}")
        
        ttk.Label(dialog, text="Component Colors", font=('Arial', 11, 'bold')).pack(pady=10)
        
        colors = [
            ('Head', 'head', '#4A90E2'),
            ('Shank', 'shank', '#50E3C2'),
            ('Thread', 'thread', '#FFA500'),
            ('Washer', 'washer', '#FFD166'),
            ('Control Points', 'control_points', '#FF6B6B'),
            ('Dimensions', 'dimension', '#FFFF00'),
        ]
        
        for text, key, default in colors:
            frame = ttk.Frame(dialog)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            ttk.Label(frame, text=text, width=15).pack(side=tk.LEFT)
            
            # Color preview
            preview = tk.Canvas(frame, width=20, height=20, highlightthickness=1)
            preview.create_rectangle(2, 2, 18, 18, fill=default, outline='black')
            preview.pack(side=tk.LEFT, padx=5)
            
            # Color picker button
            ttk.Button(
                frame,
                text="Change",
                command=lambda k=key, p=preview: self.change_color(k, p, dialog),
                width=8
            ).pack(side=tk.LEFT)
        
        # Close button
        ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=20)

    def change_color(self, component, preview_canvas, dialog):
        """Change color of a component"""
        color = colorchooser.askcolor(
            initialcolor=self.colors.get(component, '#FFFFFF'),
            title=f"Select {component} color"
        )[1]
        
        if color:
            self.colors[component] = color
            preview_canvas.delete("all")
            preview_canvas.create_rectangle(2, 2, 18, 18, fill=color, outline='black')
            self.generate_bolt()

    def add_nut(self):
        """Add nut to the bolt"""
        if 'nut' not in self.params:
            # Calculate nut dimensions based on bolt size
            d = self.params['nominal_diameter']
            self.params['nut_width'] = d * 1.7  # Standard nut width
            self.params['nut_height'] = d * 0.8  # Standard nut height
        
        self.generate_bolt()
        self.status_var.set(f"Nut added to {self.current_bolt} bolt")

    def on_mouse_press(self, event):
        """Handle mouse press for dragging"""
        if event.inaxes != self.ax or event.button != 1:
            return
        
        if not self.edit_mode:
            # Move mode
            self.dragging = True
            self.drag_offset = (event.xdata, event.ydata)
            self.status_var.set("Moving bolt...")
        elif hasattr(self, 'control_points'):
            # Edit mode - check control points
            for name, (point, circle) in self.control_points.items():
                if circle.contains(event)[0]:
                    self.dragging = True
                    self.drag_point = name
                    self.drag_offset = (event.xdata - point[0], event.ydata - point[1])
                    self.status_var.set(f"Dragging {name}")
                    return

    def on_mouse_release(self, event):
        """Handle mouse release"""
        self.dragging = False
        self.drag_point = None
        self.status_var.set(f"{self.current_bolt} Bolt - Ready")

    def on_mouse_move(self, event):
        """Handle mouse movement"""
        if not self.dragging or event.inaxes != self.ax:
            return
        
        if not self.edit_mode:
            # Move entire bolt
            dx = event.xdata - self.drag_offset[0]
            dy = event.ydata - self.drag_offset[1]
            self.drag_offset = (event.xdata, event.ydata)
            
            # Move all patches
            for patch in self.ax.patches:
                if hasattr(patch, 'set_x'):
                    patch.set_x(patch.get_x() + dx)
                    patch.set_y(patch.get_y() + dy)
                elif hasattr(patch, 'get_xy'):
                    vertices = patch.get_xy()
                    vertices[:, 0] += dx
                    vertices[:, 1] += dy
                    patch.set_xy(vertices)
            
            # Move control points
            if hasattr(self, 'control_points'):
                for name, (point, circle) in self.control_points.items():
                    new_x = point[0] + dx
                    new_y = point[1] + dy
                    circle.set_center((new_x, new_y))
                    self.control_points[name] = ((new_x, new_y), circle)
            
            self.canvas.draw_idle()
            
        elif self.drag_point:
            # Edit mode - update parameter
            x, y = event.xdata - self.drag_offset[0], event.ydata - self.drag_offset[1]
            
            if 'head_width' in self.drag_point:
                new_width = max(8, min(35, abs(x) * 2))
                self.param_vars['head_width'].set(new_width)
            elif 'head_height' in self.drag_point:
                new_height = max(3, min(15, abs(y)))
                self.param_vars['head_height'].set(new_height)
            elif 'diameter' in self.drag_point:
                new_diameter = max(5, min(25, abs(x) * 2))
                self.param_vars['nominal_diameter'].set(new_diameter)
            elif 'shank_length' in self.drag_point:
                new_length = max(10, min(150, abs(y)))
                self.param_vars['shank_length'].set(new_length)
            
            self.drag_offset = (event.xdata, event.ydata)
            self.schedule_regenerate()

    def on_mouse_scroll(self, event):
        """Handle mouse scroll for zooming"""
        if event.inaxes != self.ax:
            return
        
        zoom_factor = 1.1 if event.button == 'up' else 0.9
        cursor_x, cursor_y = event.xdata, event.ydata
        
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        
        x_width = (xlim[1] - xlim[0]) * zoom_factor
        y_width = (ylim[1] - ylim[0]) * zoom_factor
        
        self.ax.set_xlim(cursor_x - x_width/2, cursor_x + x_width/2)
        self.ax.set_ylim(cursor_y - y_width/2, cursor_y + y_width/2)
        
        self.canvas.draw_idle()

    def schedule_regenerate(self):
        """Schedule regeneration with debouncing"""
        if self.regenerate_timer:
            self.root.after_cancel(self.regenerate_timer)
        self.regenerate_timer = self.root.after(100, self.generate_bolt)

    def generate_bolt(self):
        """Generate AutoCAD-style bolt drawing"""
        try:
            # Clear previous
            self.ax.clear()
            self.control_points = {}
            
            # Update parameters
            for key, var in self.param_vars.items():
                if key in self.params:
                    self.params[key] = var.get()
            
            p = self.params
            d = p['nominal_diameter']
            hw = p['head_width']
            hh = p['head_height']
            sl = p['shank_length']
            tl = p['thread_length']
            wd = p['washer_diameter']
            wt = p['washer_thickness']
            ur = p['underhead_fillet_radius']
            
            # Calculate positions
            head_center_y = hh / 2
            shank_top_y = -hh / 2
            shank_bottom_y = shank_top_y - sl
            thread_bottom_y = shank_bottom_y - tl
            
            # ===== WASHER =====
            washer = Rectangle(
                (-wd/2, hh),
                wd, wt,
                facecolor=self.colors['washer'] if self.display_vars['color_coded'].get() else self.colors['geometry'],
                edgecolor='black',
                linewidth=1.0,
                alpha=0.8
            )
            self.ax.add_patch(washer)
            
            # ===== HEXAGON HEAD =====
            width_corner = hw / np.cos(np.pi / 6)
            radius = width_corner / 2
            angles = np.linspace(0, 2*np.pi, 7)[:-1]
            angles += np.pi / 6
            
            x_hex = radius * np.cos(angles)
            y_hex = radius * np.sin(angles) + head_center_y
            
            head = Polygon(
                np.column_stack([x_hex, y_hex]),
                closed=True,
                facecolor=self.colors['head'] if self.display_vars['color_coded'].get() else self.colors['geometry'],
                edgecolor='black',
                linewidth=1.5,
                alpha=0.9
            )
            self.ax.add_patch(head)
            
            # ===== SHANK =====
            shank = Rectangle(
                (-d/2, shank_bottom_y),
                d, sl,
                facecolor=self.colors['shank'] if self.display_vars['color_coded'].get() else self.colors['geometry'],
                edgecolor='black',
                linewidth=1.0,
                alpha=0.8
            )
            self.ax.add_patch(shank)
            
            # ===== THREAD ===== (AutoCAD-style simplified)
            # Thread body
            thread_body = Rectangle(
                (-d/2, thread_bottom_y),
                d, tl,
                facecolor=self.colors['thread'] if self.display_vars['color_coded'].get() else self.colors['geometry'],
                edgecolor='black',
                linewidth=1.0,
                alpha=0.8,
                hatch='///' if tl > 0 else None
            )
            self.ax.add_patch(thread_body)
            
            # Thread runout
            if p['thread_runout'] > 0:
                runout_start = thread_bottom_y + p['thread_runout']
                runout_height = p['thread_runout']
                
                # Create tapered runout
                runout_points = [
                    [-d/2, thread_bottom_y],
                    [-d/2 * 0.7, runout_start],
                    [d/2 * 0.7, runout_start],
                    [d/2, thread_bottom_y]
                ]
                
                runout = Polygon(
                    runout_points,
                    closed=True,
                    facecolor=self.colors['thread'] if self.display_vars['color_coded'].get() else self.colors['geometry'],
                    edgecolor='black',
                    linewidth=1.0,
                    alpha=0.7
                )
                self.ax.add_patch(runout)
            
            # ===== FILLETS =====
            fillet_center_y = -hh/2 - ur
            if ur > 0:
                fillet = Arc(
                    (0, fillet_center_y),
                    ur*2, ur*2,
                    angle=0,
                    theta1=90,
                    theta2=180,
                    color='black',
                    linewidth=1.0
                )
                self.ax.add_patch(fillet)
                
                fillet_mirror = Arc(
                    (0, fillet_center_y),
                    ur*2, ur*2,
                    angle=0,
                    theta1=0,
                    theta2=90,
                    color='black',
                    linewidth=1.0
                )
                self.ax.add_patch(fillet_mirror)
            
            # ===== NUT (if exists) =====
            if 'nut_width' in p and 'nut_height' in p:
                nut_y = thread_bottom_y - p['nut_height']
                nut_hw = p['nut_width']
                
                nut_width_corner = nut_hw / np.cos(np.pi / 6)
                nut_radius = nut_width_corner / 2
                nut_angles = np.linspace(0, 2*np.pi, 7)[:-1] + np.pi / 6
                
                x_nut = nut_radius * np.cos(nut_angles)
                y_nut = nut_radius * np.sin(nut_angles) + nut_y + p['nut_height']/2
                
                nut = Polygon(
                    np.column_stack([x_nut, y_nut]),
                    closed=True,
                    facecolor='#9B5DE5' if self.display_vars['color_coded'].get() else self.colors['geometry'],
                    edgecolor='black',
                    linewidth=1.5,
                    alpha=0.8
                )
                self.ax.add_patch(nut)
            
            # ===== CONTROL POINTS =====
            if self.edit_mode and self.display_vars['show_control_points'].get():
                control_points = [
                    ('head_width', (hw/2, head_center_y)),
                    ('head_height', (0, hh)),
                    ('diameter', (d/2, (shank_top_y + shank_bottom_y)/2)),
                    ('shank_length', (d/2 + 3, shank_bottom_y)),
                ]
                
                for name, (x, y) in control_points:
                    circle = Circle(
                        (x, y), 
                        radius=max(0.8, d * 0.08),
                        facecolor=self.colors['control_points'],
                        edgecolor='black',
                        linewidth=1.5,
                        alpha=0.9,
                        zorder=10,
                        picker=True
                    )
                    self.ax.add_patch(circle)
                    self.control_points[name] = ((x, y), circle)
            
            # ===== DIMENSIONS =====
            if self.display_vars['show_dimensions'].get():
                # Head height
                self.add_dimension(
                    hw/2 + 5, -hh/2,
                    hw/2 + 5, hh/2,
                    f'{hh:.1f}'
                )
                
                # Shank length
                self.add_dimension(
                    d/2 + 8, shank_top_y,
                    d/2 + 8, shank_bottom_y,
                    f'{sl:.1f}'
                )
                
                # Thread length
                self.add_dimension(
                    d/2 + 11, shank_bottom_y,
                    d/2 + 11, thread_bottom_y,
                    f'{tl:.1f}'
                )
                
                # Diameter
                self.add_dimension(
                    -d/2, shank_top_y + 5,
                    d/2, shank_top_y + 5,
                    f'Ø{d:.1f}',
                    horizontal=True
                )
            
            # ===== CENTER LINES =====
            if self.display_vars['show_center_lines'].get():
                self.ax.axhline(y=0, color='red', linestyle=':', linewidth=0.5, alpha=0.5)
                self.ax.axvline(x=0, color='red', linestyle=':', linewidth=0.5, alpha=0.5)
            
            # ===== GRID =====
            if self.display_vars['show_grid'].get():
                self.ax.grid(True, color=self.colors['grid'], alpha=0.3, linestyle='--')
            
            # ===== FORMATTING =====
            self.ax.set_xlabel('Width (mm)', fontsize=10, color=self.colors['foreground'])
            self.ax.set_ylabel('Length (mm)', fontsize=10, color=self.colors['foreground'])
            
            title = f"{self.current_bolt} Bolt - 2D Technical Drawing"
            if 'pitch' in p:
                title += f" | Pitch: {p['pitch']:.2f}mm"
            self.ax.set_title(title, fontsize=12, color=self.colors['foreground'], pad=15)
            
            self.ax.set_aspect('equal')
            self.ax.set_facecolor(self.colors['background'])
            self.ax.tick_params(colors=self.colors['foreground'])
            
            # Add AutoCAD-style info box
            info_text = (
                f"Bolt: {self.current_bolt}\n"
                f"Diameter: {d:.1f} mm\n"
                f"Total Length: {hh + sl + tl:.1f} mm\n"
                f"Head: {hw:.1f} × {hh:.1f} mm"
            )
            
            self.ax.text(
                0.02, 0.98, info_text,
                transform=self.ax.transAxes,
                fontsize=9,
                color=self.colors['foreground'],
                verticalalignment='top',
                bbox=dict(
                    boxstyle='round',
                    facecolor=self.colors['background'],
                    edgecolor=self.colors['accent'],
                    alpha=0.9
                )
            )
            
            # Auto-fit with padding
            padding = max(15, d * 1.5)
            x_min = min(-hw/2, -wd/2, -d/2) - padding
            x_max = max(hw/2, wd/2, d/2) + padding
            y_min = thread_bottom_y - padding
            y_max = max(hh, hh + wt) + padding
            
            self.ax.set_xlim(x_min, x_max)
            self.ax.set_ylim(y_min, y_max)
            
            self.canvas.draw_idle()
            
            # Update status
            self.status_var.set(
                f"{self.current_bolt}: Ø{d:.1f}mm, L={hh + sl + tl:.1f}mm, "
                f"Head: {hw:.1f}×{hh:.1f}mm"
            )
            
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")

    def add_dimension(self, x1, y1, x2, y2, label, horizontal=False):
        """Add dimension line with label (AutoCAD style)"""
        color = self.colors['dimension']
        
        # Dimension line
        self.ax.plot([x1, x2], [y1, y2], color=color, linewidth=1, linestyle='-', alpha=0.8)
        
        # Arrow heads
        arrow_size = 2
        if horizontal:
            # Left arrow
            self.ax.plot([x1, x1 - arrow_size], [y1, y1 - arrow_size/2], color=color, linewidth=1)
            self.ax.plot([x1, x1 - arrow_size], [y1, y1 + arrow_size/2], color=color, linewidth=1)
            # Right arrow
            self.ax.plot([x2, x2 + arrow_size], [y2, y2 - arrow_size/2], color=color, linewidth=1)
            self.ax.plot([x2, x2 + arrow_size], [y2, y2 + arrow_size/2], color=color, linewidth=1)
            
            # Label position
            label_x = (x1 + x2) / 2
            label_y = y1 + 3
            rotation = 0
        else:
            # Top arrow
            self.ax.plot([x1, x1 - arrow_size/2], [y1, y1 + arrow_size], color=color, linewidth=1)
            self.ax.plot([x1, x1 + arrow_size/2], [y1, y1 + arrow_size], color=color, linewidth=1)
            # Bottom arrow
            self.ax.plot([x2, x2 - arrow_size/2], [y2, y2 - arrow_size], color=color, linewidth=1)
            self.ax.plot([x2, x2 + arrow_size/2], [y2, y2 - arrow_size], color=color, linewidth=1)
            
            # Label position
            label_x = x1 + 3
            label_y = (y1 + y2) / 2
            rotation = 90
        
        # Label
        self.ax.text(
            label_x, label_y, label,
            ha='center', va='center',
            fontsize=8, color=color, rotation=rotation,
            bbox=dict(
                boxstyle='round,pad=0.2',
                facecolor=self.colors['background'],
                edgecolor=color,
                alpha=0.9
            )
        )

    def reset_params(self):
        """Reset parameters to current bolt standard"""
        try:
            standard = self.BOLT_STANDARDS[self.current_bolt]
            
            for key in self.param_vars:
                if key in standard:
                    self.param_vars[key].set(standard[key])
                    self.params[key] = standard[key]
            
            self.generate_bolt()
            self.status_var.set(f"Reset {self.current_bolt} to standard")
            
        except Exception as e:
            messagebox.showerror("Reset Error", f"Failed to reset: {str(e)}")

    def clear_canvas(self):
        """Clear the canvas"""
        self.ax.clear()
        self.ax.set_facecolor(self.colors['background'])
        self.ax.grid(False)
        self.canvas.draw_idle()
        self.control_points.clear()
        self.status_var.set("Canvas cleared")

    def auto_fit(self):
        """Auto-fit view to bolt"""
        try:
            self.ax.autoscale()
            self.ax.set_aspect('equal')
            self.canvas.draw_idle()
            self.status_var.set("Auto-fitted view")
        except:
            pass

    def export_current(self):
        """Export using selected format"""
        format = self.export_format.get()
        
        if format == "DXF":
            self.export_dxf()
        elif format == "PDF":
            self.export_pdf()
        elif format == "DWG":
            self.export_dwg()
        elif format == "PNG":
            self.export_image()
        elif format == "SVG":
            self.export_svg()

    def export_dxf(self):
        """Export to DXF format"""
        if not EZDXF_AVAILABLE:
            messagebox.showwarning("Warning", "Install ezdxf: pip install ezdxf")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".dxf",
            filetypes=[("DXF files", "*.dxf"), ("All files", "*.*")],
            title="Export DXF",
            initialfile=f"{self.current_bolt}_bolt.dxf"
        )
        
        if not filename:
            return
        
        try:
            doc = ezdxf.new('R2010')
            msp = doc.modelspace()
            
            # Add bolt geometry
            p = self.params
            hw = p['head_width']
            hh = p['head_height']
            d = p['nominal_diameter']
            sl = p['shank_length']
            tl = p['thread_length']
            
            # Head
            width_corner = hw / np.cos(np.pi / 6)
            radius = width_corner / 2
            angles = np.linspace(0, 2*np.pi, 7)[:-1] + np.pi / 6
            hex_points = [(radius * np.cos(a), radius * np.sin(a) + hh/2) for a in angles]
            hex_points.append(hex_points[0])
            msp.add_lwpolyline(hex_points, dxfattribs={'layer': 'BOLT_HEAD'})
            
            # Shank
            shank_points = [
                (-d/2, -hh/2), (d/2, -hh/2),
                (d/2, -hh/2 - sl), (-d/2, -hh/2 - sl),
                (-d/2, -hh/2)
            ]
            msp.add_lwpolyline(shank_points, dxfattribs={'layer': 'BOLT_SHANK'})
            
            # Thread
            thread_points = [
                (-d/2, -hh/2 - sl), (d/2, -hh/2 - sl),
                (d/2, -hh/2 - sl - tl), (-d/2, -hh/2 - sl - tl),
                (-d/2, -hh/2 - sl)
            ]
            msp.add_lwpolyline(thread_points, dxfattribs={'layer': 'BOLT_THREAD'})
            
            # Washer
            if 'washer_diameter' in p:
                wd = p['washer_diameter']
                wt = p['washer_thickness']
                washer_points = [
                    (-wd/2, hh), (wd/2, hh),
                    (wd/2, hh + wt), (-wd/2, hh + wt),
                    (-wd/2, hh)
                ]
                msp.add_lwpolyline(washer_points, dxfattribs={'layer': 'WASHER'})
            
            # Add title
            msp.add_text(
                f"{self.current_bolt} Bolt - Generated by AutoCAD-Style Bolt Generator",
                dxfattribs={'height': 2.5, 'layer': 'TITLE'}
            ).set_pos((0, -hh/2 - sl - tl - 10))
            
            doc.saveas(filename)
            messagebox.showinfo("Success", f"DXF exported to:\n{filename}")
            self.status_var.set(f"Exported {self.current_bolt} as DXF")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed: {str(e)}")

    def export_pdf(self):
        """Export to PDF format"""
        if not REPORTLAB_AVAILABLE:
            messagebox.showwarning("Warning", "Install reportlab: pip install reportlab")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Export PDF",
            initialfile=f"{self.current_bolt}_bolt.pdf"
        )
        
        if not filename:
            return
        
        try:
            self.fig.savefig(filename, format='pdf', bbox_inches='tight', 
                           dpi=300, facecolor=self.colors['background'])
            messagebox.showinfo("Success", f"PDF exported to:\n{filename}")
            self.status_var.set(f"Exported {self.current_bolt} as PDF")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed: {str(e)}")

    def export_dwg(self):
        """Export to DWG format"""
        self.export_dxf()
        messagebox.showinfo("DWG Export",
            "DXF file saved. To convert to DWG:\n"
            "1. Open in AutoCAD → Save As DWG\n"
            "2. Use ODA File Converter (free)\n"
            "3. Use online conversion tools")

    def export_image(self):
        """Export to image format"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("All files", "*.*")
            ],
            title="Export Image",
            initialfile=f"{self.current_bolt}_bolt.png"
        )
        
        if not filename:
            return
        
        try:
            fmt = 'jpg' if filename.lower().endswith('.jpg') else 'png'
            self.fig.savefig(filename, format=fmt, bbox_inches='tight', 
                           dpi=300, facecolor=self.colors['background'])
            messagebox.showinfo("Success", f"Image exported to:\n{filename}")
            self.status_var.set(f"Exported {fmt.upper()}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed: {str(e)}")

    def export_svg(self):
        """Export to SVG format"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".svg",
            filetypes=[("SVG files", "*.svg"), ("All files", "*.*")],
            title="Export SVG",
            initialfile=f"{self.current_bolt}_bolt.svg"
        )
        
        if not filename:
            return
        
        try:
            self.fig.savefig(filename, format='svg', bbox_inches='tight', 
                           dpi=300, facecolor=self.colors['background'])
            messagebox.showinfo("Success", f"SVG exported to:\n{filename}")
            self.status_var.set(f"Exported SVG")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed: {str(e)}")

def main():
    """Main application entry point"""
    root = tk.Tk()
    root.title("AutoCAD-Style Bolt Generator")
    
    # Set window size and center
    root.geometry("1400x900")
    root.update_idletasks()
    
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - 1400) // 2
    y = (screen_height - 900) // 2
    root.geometry(f"1400x900+{x}+{y}")
    
    # Create application
    app = AutoCADBoltGenerator(root)
    
    # Run main loop
    root.mainloop()

if __name__ == "__main__":
    main()
