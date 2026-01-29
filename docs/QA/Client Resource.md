
**Listing Page 

The table is listing and the raw have
- Actions
	- View
	- Edit
	- Delete


start with clients from the data we have 
- Take Majed Khasseb
----

***Create Client 

***Data Need to be added by the system 
- Natinalities (Countries)



Features needed on client creation 
- An OCR for Documents the client have and auto fill inputs where needed. 
- Input Data in multibale Languages despite the system language. 
- It need to have an option to capitlize all the letters for a selected input to have an option to get the capitlize value because some data need to be uppercases. 
- Cites and countries must be prefiled,added by the system and select from a searchable dropdown
- Postal code for selected address alos must be the same controlled and entered and selectable by a serachable dropdown.
- In add experince secion the job title also need to be enterd based on what in the countires categorize the general purpose of the job it self,like developer,driver..ets
- Need a gramer check in inputs its ok to use broswer defeautls but if there is something bettwe works withour sack or a free APIwe can use it. 
- IN Travel history once select the country it loads the visa types for it in the visa type input with the appilty to have in form adding mechanizim wich filament support (Search for in form adding relation)
- There is no personal status added to client creation like mereage ,single..ets.
- The documents uppload its not direct in the client page it must go to documents page. and i think its more rational to stya the same to upload documents in the documents area and asing the document from there. 
- For the consulation in the relation its better to have add action in view as in edit page for client aslo adding a floating button for immidiate consuliting that have option to load previus consulting and auto bind clinet on it while in vlient edit,or view page and becom unbind once we are at the home page or at the consultation page to select the client and previews consulation as context to it. 
- The appilty to attach documents from the system to AI consultant and also the appilty to consult about document its self with AI. 
- The Appilty to bind client to create actions by relation managers 

**Add Case in edit Client using the relation Manager Test

 *   Case Number auto generated , make sure is usable and             searchable
 *  Select Visa By the selected destination,load visa options for selected destination    
 * What is the submision Date for?what is the story behind        it
 * For the payment when select its status the system must          act based on the status for example the partial must let        me enter the amount and calcaute the left.
 * The appilty to have dicount option 
	 * Fixed
	 * Percentage
* The appilty to change 



----

Delete the record
- Delete all its documents
- Delete all cases 
- Delete famly memebrs
- Keep Payments
- Keep Ai consultent

Acutly there is alot happning on delete there is 

- case time line
- case documents
- case payment


What happen when delete a client 
what happen when delete a case
what happen when delete a document
what happen when delete a consultant


Delete the client dose not delete the case if the case stayed we need to preserve the client name. But preserving the client name must be done after deleting the clinet record. 
The delete operation has complexety to understand it. 


this product errors for null values read at widgets 

```
Attempt to read property "first_name" on null

```
```
App\Filament\Widgets\StatsOverviewWidgetarray_map(object(Closure), array, array)
```
---

What i do not understand for now is why we have document asing for case and client. 



---


**A note : The system configure its default based on the locaiton it serves from. will cnsider the redince or operate from so it become easy to start in most cases. to take considration. 


---


Fix by me : 
- Add create action for case
- Add create action for document
- 






